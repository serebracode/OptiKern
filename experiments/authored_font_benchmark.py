"""Read-only source-to-CFF reference-calibration ablation on authored masters.

No existing pair kerning enters inference except the explicitly declared HH/nn
calibration observations in the calibrated arm. Those pairs are excluded from
scoring. Temporary CFF fonts are private local analysis artifacts, not releases.
"""
import argparse,hashlib,json,os,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from experiments.audit_glyphs_source import load_source,audit,draw


def export_master(data,master,directory):
    glyphs={g['glyphname']:g for g in data['glyphs']};v3=int(data.get('.formatVersion',2))>=3
    cmap={}
    for name,g in glyphs.items():
        if g.get('unicode'):
            try:cmap[int(str(g['unicode']),10 if v3 else 16)]=name
            except (ValueError,TypeError):pass
    # Only the audited characters are needed, but component dependencies are
    # decomposed from the full source dictionary, not dropped.
    from experiments.audit_glyphs_source import PAIRS
    wanted={ord(c) for p in PAIRS for c in p}
    cmap={u:n for u,n in cmap.items() if u in wanted}
    order=['.notdef']+sorted(set(cmap.values())-{'.notdef'})
    charstrings={};metrics={}
    for name in order:
        if name=='.notdef':
            pen=T2CharStringPen(0,None);width=0;lsb=0
        else:
            layer=next(l for l in glyphs[name]['layers'] if l['layerId']==master['id'])
            width=float(layer['width']);pen=T2CharStringPen(width,None)
            draw(glyphs,name,master['id'],pen)
            from fontTools.pens.boundsPen import BoundsPen
            bounds=BoundsPen(None);draw(glyphs,name,master['id'],bounds)
            lsb=bounds.bounds[0] if bounds.bounds else 0
        charstrings[name]=pen.getCharString();metrics[name]=(round(width),round(lsb))
    upm=int(data.get('unitsPerEm',1000));fb=FontBuilder(upm,isTTF=False)
    fb.setupGlyphOrder(order);fb.setupCharacterMap(cmap)
    fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=round(upm*.95),descent=-round(upm*.25))
    label=data['familyName']+'-'+master['id']
    fb.setupNameTable({'familyName':data['familyName'],'styleName':'Analysis','uniqueFontIdentifier':label,'fullName':label,'psName':label})
    fb.setupOS2(sTypoAscender=round(upm*.95),sTypoDescender=-round(upm*.25),usWinAscent=upm,usWinDescent=round(upm*.3))
    fb.setupPost();fb.setupCFF(label,{},charstrings,{})
    path=directory/(label+'.otf');fb.save(path)
    return path


def one(job):
    path,source,master,size,selected_pairs,kernel,sampling=job
    from PIL import ImageFont
    import uharfbuzz as hb
    from experiments.font_benchmark import render_pair
    from optikern.scope_model import ScopePairModel
    if kernel=='visible':
        from optikern.visible_field import VisibleFieldPairModel as ScopePairModel
    if kernel=='equidistant':
        from optikern.equidistant_field import EquidistantFieldPairModel as ScopePairModel
    if kernel=='opposing':
        from optikern.opposing_gradient_field import OpposingGradientFieldPairModel as ScopePairModel
    if kernel=='gradient_only':
        from optikern.gradient_only_field import GradientOnlyFieldPairModel as ScopePairModel
    from optikern.directional_field import Config
    from optikern.strength import quantize_kerning
    if kernel=='coverage':
        from optikern.coverage_field import CoveragePairModel as ScopePairModel
        from experiments.coverage_render import render_coverage_pair
    upm=source['upm']
    font=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    hbf=hb.Font(hb.Face(path.read_bytes()));hbf.scale=(int(upm),int(upm))
    fine_font=ImageFont.truetype(str(path),size*sampling,layout_engine=ImageFont.Layout.BASIC) if kernel=='coverage' else None
    def render(pair):
        buf=hb.Buffer();buf.add_str(pair[0]);buf.guess_segment_properties()
        hb.shape(hbf,buf,{'kern':False,'liga':False,'clig':False})
        advance=sum(p.x_advance for p in buf.glyph_positions)*size/upm
        if kernel=='coverage':return render_coverage_pair(fine_font,pair,size,advance,sampling)
        return render_pair(font,pair,size,advance=advance,raqm=False)
    cfg=Config(sigmas=(size/16,size/8),movement_weight=2.)
    rows_by_pair={r['pair']:r for r in master['pairs']}
    refs={'zero':{},'authored':{}}
    for key in ('HH','nn'):
        masks,band=render(key);value=rows_by_pair[key]['value']
        if value is None:raise ValueError('Ambiguous reference')
        shift=round(value*size/upm)
        refs['zero'][key]=ScopePairModel(*masks,band,[0],cfg).measure(0)
        refs['authored'][key]=ScopePairModel(*masks,band,[shift],cfg).measure(shift)
    rows=[];shifts=range(round(-.24*size),round(.15*size)+1)
    for observed in master['pairs']:
        pair=observed['pair']
        if selected_pairs and pair not in selected_pairs:continue
        if pair in ('HH','nn') or observed['value'] is None:continue
        masks,band=render(pair);key='nn' if all(c.islower() for c in pair) else 'HH'
        model=ScopePairModel(*masks,band,shifts,cfg)
        prediction={}
        for variant in ('zero','authored'):
            k,m,objective=model.fit(refs[variant][key])
            prediction[variant]={'raw':k*upm/size,'boundary':k in (shifts.start,shifts.stop-1),'energy_ratio':m.energy/refs[variant][key].energy,
                                 'strengths':{str(s):quantize_kerning(k*upm/size*s/100) for s in (35,89,100)}}
        rows.append({'pair':pair,'author':observed['value'],'origin':observed['origin'],'reference':key,'prediction':prediction})
    metrics={}
    for variant in ('zero','authored'):
        metrics[variant]={str(s):{'pairs':len(rows),'mae_font_units':sum(abs(r['prediction'][variant]['strengths'][str(s)]-r['author']) for r in rows)/len(rows),
                                 'boundary_count':sum(r['prediction'][variant]['boundary'] for r in rows)} for s in (35,89,100)}
    return {'family':source['family'],'master':master['name'],'source_sha256':source['source_sha256'],
            'reference_values':{key:rows_by_pair[key]['value'] for key in ('HH','nn')},'rows':rows,'metrics':metrics}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sources',nargs='+',type=Path);p.add_argument('--temporary-font-dir',type=Path,required=True)
    p.add_argument('--sampling',type=int,choices=(2,4,8),default=4);p.add_argument('--master');p.add_argument('--kernel',choices=('full','visible','coverage','equidistant','opposing','gradient_only'),default='full');p.add_argument('--size',type=int,default=80);p.add_argument('--pairs',nargs='*');p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=3);args=p.parse_args()
    args.temporary_font_dir.mkdir(parents=True,exist_ok=True)
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
    jobs=[];hashes={};start=time.monotonic()
    for path in args.sources:
        data,digest=load_source(path);hashes[path]=digest;report=audit(data,digest)
        for master,metadata in zip(data['fontMaster'],report['masters']):
            if args.master and metadata['name']!=args.master:continue
            jobs.append((export_master(data,master,args.temporary_font_dir),report,metadata,args.size,args.pairs,args.kernel,args.sampling))
    results=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for row in pool.map(one,jobs):
            results.append(row);print(row['family'],row['master'],row['metrics'],flush=True)
    for path,digest in hashes.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Source changed')
    args.output.write_text(json.dumps({'arms':['zero HH/nn references','authored HH/nn references only'],
        'kernel':args.kernel,'sampling':args.sampling if args.kernel=='coverage' else None,'size':args.size,'pairs':sum(len(r['rows']) for r in results),'seconds':time.monotonic()-start,'masters':results,
        'limits':['Private, temporary decomposed unhinted CFF exports; raster backend differs from native Glyphs.',
                  'Explicit component transforms evaluated, native automatic alignment not executed.',
                  'Only master outlines, no interpolated instances.',
                  'Authored arm is reference-conditioned, not blind inference from zero. HH/nn excluded from scoring.',
                  'Reference shifts rounded to the selected raster grid; small authored corrections may quantize to zero.',
                  'No parameter tuning, no author pair targets in inference, no source modification.',
                  'These user-supplied families are development diagnostics, not the frozen 46-font regression corpus.']},ensure_ascii=False,indent=2,allow_nan=False))


if __name__=='__main__':main()
