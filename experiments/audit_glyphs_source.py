"""Read-only Glyphs 2/3 source audit. Requires macOS plutil and fontTools.

Output includes derived measurements, never complete outlines or source paths.
Sources are not opened in Glyphs or modified. Interpolated instances are listed,
not silently treated as master outlines.
"""
import argparse,hashlib,json,math,plistlib,re,subprocess
from pathlib import Path
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.transformPen import TransformPen

PAIRS=[tuple(p) for p in 'HH HO OH OO nn no on oo AV VA AT TA AW WA AY YA To Ta Te Ty LT LA CO OC rn ri ro ГА АГ ТА АТ УА АУ ЛТ ТЛ H. .H O. .O H, ,H O, ,O'.split()]


def load_source(path):
    before=path.read_bytes()
    result=subprocess.run(['plutil','-convert','xml1','-o','-',str(path)],check=True,capture_output=True)
    data=plistlib.loads(result.stdout)
    if before!=path.read_bytes():raise ValueError('Source changed during read')
    return data,hashlib.sha256(before).hexdigest()


def groups(g):
    return g.get('kernLeft',g.get('leftKerningGroup')),g.get('kernRight',g.get('rightKerningGroup'))


def resolve(table,a,b,glyphs):
    ga,gb=glyphs[a],glyphs[b];_,ag=groups(ga);bg,_=groups(gb)
    keys=[(a,b,'glyph-glyph')]
    if bg:keys.append((a,'@MMK_R_'+bg,'glyph-class'))
    if ag:keys.append(('@MMK_L_'+ag,b,'class-glyph'))
    if ag and bg:keys.append(('@MMK_L_'+ag,'@MMK_R_'+bg,'class-class'))
    records=[{'left':x,'right':y,'kind':kind,'value':float(table[x][y])} for x,y,kind in keys if x in table and y in table[x]]
    # Crossing one-sided exceptions can be ambiguous across shaping engines.
    conflict=len(records)>1 and records[0]['kind']=='glyph-class' and records[1]['kind']=='class-glyph' and records[0]['value']!=records[1]['value']
    return {'value':records[0]['value'] if records and not conflict else None if conflict else 0.,
            'origin':records[0]['kind'] if records else 'implicit-zero','records':records,'conflict':conflict}


def numbers(value):
    if isinstance(value,(list,tuple)):return tuple(map(float,value))
    return tuple(map(float,re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',value)))


def draw(glyphs,name,master,pen,stack=()):
    if name in stack:raise ValueError('Component cycle')
    layer=next((l for l in glyphs[name]['layers'] if l['layerId']==master),None)
    if layer is None:raise ValueError('Missing master layer')
    for shape in layer.get('shapes',layer.get('paths',[]))+layer.get('components',[]):
        if 'nodes' in shape:
            if str(shape.get('closed','1')) not in ('1','True'):raise ValueError('Open path not supported by audit')
            point=PointToSegmentPen(pen);point.beginPath()
            for n in shape['nodes']:
                x,y,kind=(n.split()[:3] if isinstance(n,str) else n[:3])
                t=kind.lower();segment=None if t in ('o','offcurve') else 'curve' if t.startswith('c') else 'qcurve' if t.startswith('q') else 'line' if t.startswith('l') else 'invalid'
                if segment=='invalid':raise ValueError('Unsupported node type')
                point.addPoint((float(x),float(y)),segmentType=segment)
            point.endPath()
        else:
            ref=shape.get('ref',shape.get('name'))
            if not ref:raise ValueError('Unknown shape')
            if 'transform' in shape:transform=numbers(shape['transform'])
            else:
                sx,sy=numbers(shape.get('scale',[1,1]));tx,ty=numbers(shape.get('pos',[0,0]));angle=math.radians(float(shape.get('angle',0)))
                transform=(sx*math.cos(angle),sx*math.sin(angle),-sy*math.sin(angle),sy*math.cos(angle),tx,ty)
            draw(glyphs,ref,master,TransformPen(pen,transform),stack+(name,))
    return layer


def audit(data,digest):
    glyphs={g['glyphname']:g for g in data['glyphs']};v3=int(data.get('.formatVersion',2))>=3
    cmap={}
    for g in glyphs.values():
        if g.get('unicode'):
            try:cmap[chr(int(str(g['unicode']),10 if v3 else 16))]=g['glyphname']
            except (ValueError,TypeError):pass
    out={'family':data['familyName'],'source_sha256':digest,'source_format':3 if v3 else 2,'upm':float(data.get('unitsPerEm',1000)),
         'glyph_count':len(glyphs),'masters':[],'instances':[{'name':i.get('name'),'axes':i.get('axesValues'),'weight':i.get('interpolationWeight'),'active':str(i.get('active',i.get('isActive','1')))!='0'} for i in data.get('instances',[])],
         'limits':['Master layers only; instance interpolation is not evaluated.',
                   'Absence of a record is not an expert confirmation of correct zero spacing.',
                   'Bounds include cubic extrema and explicit component transforms; native auto-alignment and custom shaping not evaluated.',
                   'Bounding-box gaps are not minimum contour distance; negative values can be safe for diagonals.',
                   'No inference run or independent perceptual quality measurement.']}
    kerning=data.get('kerningLTR',data.get('kerning',{}))
    selected={cmap[c] for pair in PAIRS for c in pair if c in cmap}
    for m in data['fontMaster']:
        table=kerning.get(m['id'],{});measures={}
        for name in sorted(selected):
            g=glyphs[name];left,right=groups(g);value={'left_group':left,'right_group':right}
            try:
                pen=BoundsPen(None);layer=draw(glyphs,name,m['id'],pen);width=float(layer['width'])
                value.update(width=width,bounds=pen.bounds,lsb=pen.bounds[0] if pen.bounds else None,rsb=width-pen.bounds[2] if pen.bounds else None)
            except (ValueError,KeyError,TypeError) as e:value['measurement_error']=str(e)
            measures[name]=value
        pairs=[]
        for a,b in PAIRS:
            if a not in cmap or b not in cmap:continue
            na,nb=cmap[a],cmap[b];r=resolve(table,na,nb,glyphs);r.update(pair=a+b,names=[na,nb])
            ma,mb=measures[na],measures[nb]
            if ma.get('rsb') is not None and mb.get('lsb') is not None and r['value'] is not None:
                r['bounding_box_gap_before']=ma['rsb']+mb['lsb'];r['bounding_box_gap_after']=r['bounding_box_gap_before']+r['value']
                # This can be negative for safe diagonals: not contour distance.
            pairs.append(r)
        records=[(a,b,float(v)) for a,bs in table.items() for b,v in bs.items()]
        out['masters'].append({'id':m['id'],'name':m.get('name',m.get('custom',m.get('weight','Regular'))),'axes':m.get('axesValues'),'weight':m.get('weightValue'),
            'metrics':m.get('metricValues',{k:m.get(k) for k in ('capHeight','xHeight','ascender','descender')}),
            'records':len(records),'explicit_zero_records':sum(v==0 for a,b,v in records),
            'class_class_records':sum(a.startswith('@MMK_') and b.startswith('@MMK_') for a,b,v in records),
            'glyph_measurements':measures,'pairs':pairs})
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    data,digest=load_source(a.source);report=audit(data,digest)
    if hashlib.sha256(a.source.read_bytes()).hexdigest()!=digest:raise ValueError('Source changed during audit')
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    print(report['family'],[(m['name'],m['records']) for m in report['masters']])
