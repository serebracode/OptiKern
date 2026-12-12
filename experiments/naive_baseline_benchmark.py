"""Geometric floor and zero/nonzero decomposition on the frozen pair protocol.

Each rule equalizes one statistic of the gap between two glyphs to the same
statistic of its HH or nn reference at zero kerning. The gap of a raster row
is the white run between the left glyph's rightmost ink and the right glyph's
leftmost ink in that row. Rules: `bbox` the bounding-box gap, `area` the sum
of row gaps, `mean_gap` their mean, `q25_gap` and `median_gap` row-gap
quantiles, `cap1.5`/`cap2` the sum with each row capped at 1.5/2 reference
gaps. Nothing is fitted. The same pairs, author values and Strength blend as
the field model are used, so this is a floor check for that model on its own
author-kerning yardstick, not a perceptual test.

Errors are also split by whether the author kerned the pair, and zero rows by
whether any kern lookup of the binary mentions the pair. `hybrid` keeps the
field model as the decision to kern (its raw correction is nonzero and at
least a gate) and takes the value from `mean_gap`; its two numbers are chosen
family-held-out. This is development evidence on inspected fonts.

python -m experiments.naive_baseline_benchmark results.json \
    --font-dir /path/to/corpus46 --manifest corpus46-manifest.json --output report.json
"""
import argparse, hashlib, json, statistics
from collections import defaultdict
from pathlib import Path
import numpy as np
import uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version, features
from fontTools.ttLib import TTFont
from optikern.strength import quantize_kerning

QUANTILES={'q25_gap':.25,'median_gap':.5}
CAPS={'cap1.5':1.5,'cap2':2.}
RULES=('bbox','area','mean_gap')+tuple(QUANTILES)+tuple(CAPS)
METHODS=('field',)+RULES
STRENGTHS=(0,35,60,70,80,89,100)
GATES=(0,12.5,25,37.5,50)
VALUE_STRENGTHS=tuple(range(20,91,3))
# The field model's registered search grid and minimum clearance at size 80, in 1000-em units.
LIMITS=(-237.5,150.)
MIN_CLEARANCE=12.5
CONTROLS={'HH','nn','НН'}
PRODUCTION_WEIGHT='2.0'


def reference(pair):return 'nn' if pair[0].islower() and pair[1].islower() else 'HH'


def advance(font,text):
    buffer=hb.Buffer();buffer.add_str(text);buffer.guess_segment_properties()
    hb.shape(font,buffer,{'kern':False,'liga':False,'clig':False})
    return sum(p.x_advance for p in buffer.glyph_positions)


def glyph_rows(pillow,char):
    """y, leftmost ink and rightmost ink + 1 for every raster row with ink, in pixels from the anchor."""
    left,top,right,bottom=pillow.getbbox(char)
    if right<=left or bottom<=top:return None
    image=Image.new('L',(right-left,bottom-top))
    ImageDraw.Draw(image).text((-left,-top),char,font=pillow,fill=255,anchor='la')
    mask=np.asarray(image)>=128
    present=np.flatnonzero(mask.any(axis=1))
    first=mask[present].argmax(axis=1)
    last=mask.shape[1]-1-mask[present,::-1].argmax(axis=1)
    return np.stack([present+top,left+first,left+last+1],axis=1).astype(float)


def facing_gaps(left,right,advance_left):
    """Left glyph's right hull end to the following glyph's left hull start, per row where both have ink."""
    top=int(min(left[0,0],right[0,0]));bottom=int(max(left[-1,0],right[-1,0]))+1
    end=np.full(bottom-top,np.nan);start=np.full(bottom-top,np.nan)
    end[left[:,0].astype(int)-top]=left[:,2];start[right[:,0].astype(int)-top]=right[:,1]+advance_left
    both=~(np.isnan(end)|np.isnan(start))
    return start[both]-end[both]


def equalize(gaps,target):
    """Smallest shift whose sum(max(0, gap + shift)) reaches target; exact between breakpoints."""
    widest=np.sort(gaps)[::-1];total=np.cumsum(widest)
    # The count widest rows stay positive; the sum is linear between breakpoints.
    candidate=(target-total)/np.arange(1,len(widest)+1)
    upper=np.concatenate((-widest[1:],[np.inf]))
    valid=np.flatnonzero((candidate>=-widest-1e-9)&(candidate<upper+1e-9))
    return candidate[valid[0]] if len(valid) else -widest[0]


def bisect(function,target):
    """Shift with a nondecreasing function(shift) == target."""
    low,high=-1e5,1e5
    for _ in range(60):
        middle=(low+high)/2
        if function(middle)<target:low=middle
        else:high=middle
    return (low+high)/2


def predict(pair,geometry,scale):
    """Raw corrections in 1000-em units, or empty where the rules are undefined."""
    left,right=(geometry[c] for c in pair);ref=geometry[reference(pair)+'_pair']
    advance_left=geometry['_advances'][pair[0]]
    gaps=facing_gaps(left,right,advance_left);reference_gaps=ref['gaps']
    if not len(gaps) or not len(reference_gaps):return {}
    rules={'bbox':ref['bbox']-(advance_left-left[:,2].max()+right[:,1].min()),
           'area':equalize(gaps,reference_gaps.sum()),
           'mean_gap':equalize(gaps,reference_gaps.mean()*len(gaps))}
    for name,quantile in QUANTILES.items():
        rules[name]=np.quantile(reference_gaps,quantile)-np.quantile(gaps,quantile)
    for name,factor in CAPS.items():
        cap=factor*reference_gaps.mean()
        rules[name]=bisect(lambda shift:np.minimum(np.maximum(gaps+shift,0),cap).sum(),
                           np.minimum(reference_gaps,cap).sum())
    # The field model keeps one raster pixel of clearance; no rule may close the narrowest row further.
    floor=MIN_CLEARANCE-gaps.min()*scale
    out={'overlapping_rows':len(gaps)}
    for name,value in rules.items():
        value=float(np.clip(max(value*scale,floor),*LIMITS))
        out[name]=round(value,2);out[name+'_boundary']=value in LIMITS
    return out


def recorded(tt,names):
    """Whether any kern lookup of the binary mentions the pair; a mention may still carry zero."""
    first,second=names;found=False
    if 'GPOS' in tt:
        table=tt['GPOS'].table
        for feature in table.FeatureList.FeatureRecord:
            if feature.FeatureTag!='kern':continue
            for index in feature.Feature.LookupListIndex:
                lookup=table.LookupList.Lookup[index]
                if lookup.LookupType not in (2,9):continue
                for sub in lookup.SubTable:
                    if lookup.LookupType==9:sub=sub.ExtSubTable
                    if sub.Format==1:
                        if first in sub.Coverage.glyphs:
                            found|=any(pair.SecondGlyph==second for pair in sub.PairSet[sub.Coverage.glyphs.index(first)].PairValueRecord)
                    else:found|=bool(sub.ClassDef1.classDefs.get(first,0) or sub.ClassDef2.classDefs.get(second,0))
    if not found and 'kern' in tt:found|=any((first,second) in sub.kernTable for sub in tt['kern'].kernTables)
    return 'recorded' if found else 'unrecorded'


def measure(path,rows):
    """Geometry of one binary; `rows` supply the pair inventory."""
    data=Path(path).read_bytes()
    with TTFont(path) as tt:upm=tt['head'].unitsPerEm;cmap=dict(tt.getBestCmap() or {})
    face=hb.Face(data);font=hb.Font(face);font.scale=(upm,upm)
    # One pixel per font unit: a finer grid than the 80px field raster.
    pillow=ImageFont.truetype(path,upm,layout_engine=ImageFont.Layout.BASIC)
    chars=sorted({c for row in rows for c in row['pair']}|{'H','n'})
    geometry={c:glyph_rows(pillow,c) for c in chars}
    geometry['_advances']={c:advance(font,c) for c in chars}
    with TTFont(path) as tt:
        mentions={row['pair']:recorded(tt,(cmap[ord(row['pair'][0])],cmap[ord(row['pair'][1])])) for row in rows}
    for name in ('HH','nn'):
        left,right=geometry[name[0]],geometry[name[1]]
        if left is None or right is None:continue
        advance_left=geometry['_advances'][name[0]]
        geometry[name+'_pair']={'gaps':facing_gaps(left,right,advance_left),
                                'bbox':advance_left-left[:,2].max()+right[:,1].min()}
    scale=1000/upm
    return {'sha256':hashlib.sha256(data).hexdigest(),'upm':upm,'rows':[
        {**row,'reference':reference(row['pair']),'record':mentions[row['pair']],
         **predict(row['pair'],geometry,scale)}
        for row in rows if reference(row['pair'])+'_pair' in geometry]}


def field_raw(row,holdout):
    """The production movement-weight prediction, or None when no placement was found."""
    if holdout:
        prediction=row['predictions'].get('baseline')
        return prediction and prediction['raw']
    trials=row.get('movement_trials')
    return trials[PRODUCTION_WEIGHT]['raw'] if trials else None


def load(results,font_dir,holdout):
    """Per-font pair rows; holdout reports store the author and baseline under other keys."""
    fonts=[]
    for font in results:
        measured=measure(font_dir/font['file' if holdout else 'path'],font['rows'])
        if measured['sha256']!=font['sha256']:raise ValueError('Frozen binary hash changed: '+str(font.get('file') or font.get('path')))
        pairs=[]
        for r in measured['rows']:
            pair={'pair':r['pair'],'author':r['author' if holdout else 'native'],'zero':0,'record':r['record'],
                  'field':field_raw(r,holdout),**{m:r.get(m) for m in RULES},
                  'boundary':[m for m in RULES if r.get(m+'_boundary')]}
            if 'movement_trials' in r:
                pair['isotropic']=r['isotropic']
                pair['weights']={w:t['raw'] for w,t in r['movement_trials'].items()}
            pairs.append(pair)
        fonts.append({**font,'upm':measured['upm'],'pairs':pairs})
    return fonts


def prediction(row,method,strength):
    """Integer font units after Strength, normalized to 1000 em, as in compare_strength_corpora."""
    if row[method] is None:return None
    return quantize_kerning(row[method]*strength/100*row['upm']/1000)*1000/row['upm']


def hybrid(row,parameters,gap=None):
    """The field model decides whether to kern; the mean-gap rule supplies the value."""
    gate,strength=parameters
    if row['field'] is None or abs(row['field'])<gate:return 0.0
    return (gap[(id(row),strength)] if gap else prediction(row,'mean_gap',strength)) or 0.0


def split(rows):
    """Pairs the author kerned and pairs left at zero."""
    nonzero=[r for r in rows if r['author']!=0]
    return {'all':rows,'nonzero':nonzero,'zero':[r for r in rows if r['author']==0]}


def quantized(rows,method):
    """Prediction of every row at every Strength from 0 to 100, indexed by row identity."""
    return {(id(r),s):prediction(r,method,s) for r in rows for s in range(101)}


def signed_errors(data,values,strength):
    """Model minus author for the rows a method scores at one Strength."""
    return [values[(id(r),strength)]-r['author'] for r in data if values[(id(r),strength)] is not None]


def mae(data,values,strength,signed=False):
    errors=signed_errors(data,values,strength)
    return statistics.mean(errors if signed else [abs(e) for e in errors]) if errors else None


def report(rows,method):
    """Author error by whether the author kerned the pair; every minimum is a post-hoc Strength."""
    if not rows:return None
    groups=split(rows);families=defaultdict(list);pairs=defaultdict(list);labels=defaultdict(list)
    for r in rows:families[r['family']].append(r);pairs[r['pair']].append(r);labels[r['label']].append(r)
    values=quantized(rows,method)
    # A zero the binary never mentions is weaker evidence than one with a record.
    unrecorded=[r for r in groups['zero'] if r.get('record')=='unrecorded']
    mentioned=[r for r in groups['zero'] if r.get('record')=='recorded']
    def at(strength):
        return {'all':mae(rows,values,strength),'nonzero':mae(groups['nonzero'],values,strength),'zero':mae(groups['zero'],values,strength),
                'zero_unrecorded':mae(unrecorded,values,strength),'zero_recorded':mae(mentioned,values,strength),
                'nonzero_signed':mae(groups['nonzero'],values,strength,True),
                'family_balanced':statistics.mean(mae(g,values,strength) for g in families.values())}
    valid=[r for r in rows if r[method] is not None];scored=[r for r in groups['nonzero'] if r[method] is not None]
    choose=lambda data:min(range(101),key=lambda s:(mae(data,values,s),s))
    all_best,nonzero_best=choose(valid),choose(scored)
    errors=[abs(e) for e in signed_errors(scored,values,nonzero_best)]
    return {'undefined_rows':len(rows)-len(valid),'zero_unrecorded_rows':len(unrecorded),
            'boundary_rows':sum(method in r.get('boundary',()) for r in valid),
            'per_strength':{str(s):at(s) for s in STRENGTHS},
            'all_best':{'strength':all_best,**at(all_best)},
            'nonzero_best':{'strength':nonzero_best,**at(nonzero_best),
                            'within_10':sum(e<=10 for e in errors),'within_20':sum(e<=20 for e in errors),
                            'sign_agree':sum((e+r['author']>0)==(r['author']>0) for r,e in zip(scored,signed_errors(scored,values,nonzero_best)))},
            'families_at_all_best':{k:mae(g,values,all_best) for k,g in sorted(families.items())},
            # Kerned pairs of each font at the Strength that is best for kerned pairs.
            'fonts_at_nonzero_best':{k:mae([r for r in g if r['author']!=0],values,nonzero_best) for k,g in sorted(labels.items())},
            'pairs_at_nonzero_best':{k:{'author':statistics.mean(r['author'] for r in g),'mae':mae(g,values,nonzero_best),
                                        'signed':mae(g,values,nonzero_best,True),'raw':statistics.mean(r[method] for r in g)}
                                      for k,g in sorted(pairs.items())}}


def by_family(rows):
    """Leave one family out: choose each model's numbers on the others, score the held-out family."""
    families=sorted({r['family'] for r in rows})
    field,gap=quantized(rows,'field'),quantized(rows,'mean_gap')
    models={'field':(list(range(101)),lambda r,p:field[(id(r),p)]),
            'mean_gap':(list(range(101)),lambda r,p:gap[(id(r),p)]),
            'hybrid':([(g,s) for g in GATES for s in VALUE_STRENGTHS],lambda r,p:hybrid(r,p,gap))}
    out={}
    for name,(parameters,model) in models.items():
        def score(data,parameter):
            errors=[abs(model(r,parameter)-r['author']) for r in data if model(r,parameter) is not None]
            return statistics.mean(errors) if errors else None
        choose=lambda data:min(parameters,key=lambda p:(score(data,p),str(p)))
        folds=[]
        for family in families:
            chosen=choose([r for r in rows if r['family']!=family])
            folds.append({'family':family,'parameters':chosen,
                          'mae':score([r for r in rows if r['family']==family],chosen)})
        chosen=choose(rows);groups=split(rows)
        out[name]={'family_held_out_mae':statistics.mean(f['mae'] for f in folds) if folds else None,
                   'folds':folds,'full_data_parameters':chosen,'full_data_all':score(rows,chosen),
                   'full_data_nonzero':score(groups['nonzero'],chosen),'full_data_zero':score(groups['zero'],chosen)}
    return out


def movement_weights(rows):
    """Stored field variants scored separately on pairs the author did and did not kern."""
    rows=[r for r in rows if 'weights' in r]
    if not rows:return None
    groups=split(rows);out={}
    for name in sorted(rows[0]['weights'],key=float)+['isotropic']:
        raw=lambda r:r['weights'].get(name) if name!='isotropic' else r['isotropic']
        def mae(data,strength):
            values=[abs(quantize_kerning(raw(r)*strength/100*r['upm']/1000)*1000/r['upm']-r['author'])
                    for r in data if raw(r) is not None]
            return statistics.mean(values) if values else None
        nonzero=[r for r in groups['nonzero'] if raw(r) is not None]
        all_best=min(range(101),key=lambda s:(mae(rows,s),s));nonzero_best=min(range(101),key=lambda s:(mae(nonzero,s),s))
        out[name]={'at_35':{k:mae(v,35) for k,v in groups.items()},
                   'all_best':{'strength':all_best,**{k:mae(v,all_best) for k,v in groups.items()}},
                   'nonzero_best':{'strength':nonzero_best,**{k:mae(v,nonzero_best) for k,v in groups.items()}},
                   'raw_mean_nonzero':statistics.mean(raw(r) for r in nonzero) if nonzero else None}
    return out


def cohorts(fonts):
    rows=[{**r,'family':f['family'],'label':f['label'],'mode':f['mode'],'upm':f['upm']}
          for f in fonts for r in f['pairs'] if r['pair'] not in CONTROLS]
    proportional=[r for r in rows if r['mode']=='proportional']
    cyrillic=lambda r:any('\u0400'<=c<='\u052f' for c in r['pair'])
    return {'proportional':proportional,
            'proportional_cyrillic':[r for r in proportional if cyrillic(r)],
            'proportional_latin':[r for r in proportional if not cyrillic(r)],
            'mono':[r for r in rows if r['mode']=='mono'],
            'latin_subset':[r for r in rows if r['mode']=='latin subset']}


def cell(value):return '     -' if value is None else f'{value:6.2f}'


def transfer(rows,field_strength,gate,value_strength):
    """Score numbers chosen on another corpus without refitting."""
    groups=split(rows)
    field,gap=quantized(rows,'field'),quantized(rows,'mean_gap')
    score=lambda data,fn:statistics.mean(abs(fn(r)-r['author']) for r in data if fn(r) is not None)
    return {'field_strength':field_strength,'gate':gate,'value_strength':value_strength,
            'field':{k:score(v,lambda r:field[(id(r),field_strength)]) for k,v in groups.items()},
            'hybrid':{k:score(v,lambda r:hybrid(r,(gate,value_strength),gap)) for k,v in groups.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path);p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--manifest',type=Path,help='corpus manifest for family keys and modes')
    p.add_argument('--holdout',action='store_true',help='results use the holdout report format')
    p.add_argument('--field-strength',type=int,default=51,help='field Strength chosen elsewhere')
    p.add_argument('--gate',type=float,help='hybrid gate chosen elsewhere, for transfer')
    p.add_argument('--value-strength',type=int,help='hybrid value Strength chosen elsewhere, for transfer')
    a=p.parse_args()
    results=json.loads(a.results.read_text())
    if isinstance(results,dict):results=results['fonts']
    manifest={e['historical_label']:e for e in json.loads(a.manifest.read_text())} if a.manifest else {}
    fonts=load(results,a.font_dir,a.holdout)
    for f in fonts:
        if a.holdout:f['label']=f['family']+'-'+str(f['weight']);f['mode']='proportional'
        else:
            entry=manifest[f['historical_label']]
            f['label']=f['historical_label'];f['family']=entry['family_key'];f['mode']=entry['historical_mode']
    groups=cohorts(fonts);proportional=groups['proportional']
    result={'backend':f'pillow {pillow_version} freetype {features.version("freetype2")}',
            'field_model':f'movement weight {PRODUCTION_WEIGHT} raw predictions from the supplied results',
            'rules':{'bbox':'pair bounding-box gap equals the reference gap',
                     'area':'sum of row gaps equals the reference sum',
                     'mean_gap':'mean row gap equals the reference mean',
                     **{k:f'row-gap quantile {q} equals the reference quantile' for k,q in QUANTILES.items()},
                     **{k:f'sum of row gaps capped at {c} reference gaps equals the reference sum' for k,c in CAPS.items()}},
            'hybrid_rule':{'gate':f'field raw correction nonzero and at least the gate, from {GATES}',
                           'value':f'mean_gap at a Strength from {VALUE_STRENGTHS[0]} to {VALUE_STRENGTHS[-1]}'},
            'limits':['Author kerning is an empirical reference, not perceptual truth.',
                      'Zero author values may mean missing records, not an approved zero.',
                      'No rule is fitted; every best Strength and the hybrid numbers are post-hoc or family-held-out.',
                      'Baselines have no collision check beyond the field model clearance and search grid.',
                      'Row gaps come from a binary raster at one pixel per font unit and ignore facing direction.',
                      'Field predictions use the installed binary 80px backend, not the coverage refinement.'],
            # Stored field variants are already in the supplied results; keep only derived rows here.
            'fonts':[{k:f[k] for k in ('label','sha256','upm')}|{'rows':[
                {k:v for k,v in r.items() if k not in ('weights','isotropic','overlapping_rows') and (k!='boundary' or v)}
                for r in f['pairs']]} for f in fonts],
            'cohorts':{name:{m:report(rows,m) for m in ('zero',)+METHODS} if rows else None for name,rows in groups.items()},
            'weights':movement_weights(proportional),'hybrid':by_family(proportional),
            'transfer':transfer(proportional,a.field_strength,a.gate,a.value_strength) if a.gate is not None and a.value_strength is not None else None}
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    for name,methods in result['cohorts'].items():
        if not methods:continue
        print(f"{name}: {len(groups[name])} rows, {len(split(groups[name])['nonzero'])} with author kerning")
        for method,m in methods.items():
            print(f"  {method:10} all-best {m['all_best']['strength']:3}% {cell(m['all_best']['all'])}"
                  f" (nonzero {cell(m['all_best']['nonzero'])}, zero {cell(m['all_best']['zero'])})"
                  f" | nonzero-best {m['nonzero_best']['strength']:3}% {cell(m['nonzero_best']['nonzero'])}"
                  f" (within 20: {m['nonzero_best']['within_20']})")
    for name,m in (result['weights'] or {}).items():
        print(f"  weight {name:7} at 35% all {cell(m['at_35']['all'])} nonzero {cell(m['at_35']['nonzero'])} zero {cell(m['at_35']['zero'])}"
              f" | all-best {m['all_best']['strength']:3}% {cell(m['all_best']['all'])}"
              f" | nonzero-best {m['nonzero_best']['strength']:3}% {cell(m['nonzero_best']['nonzero'])}")
    for name,m in result['hybrid'].items():
        print(f"  {name:9} family-held-out {cell(m['family_held_out_mae'])} | full data {m['full_data_parameters']}:"
              f" all {cell(m['full_data_all'])} nonzero {cell(m['full_data_nonzero'])} zero {cell(m['full_data_zero'])}")
    if result['transfer']:print('  transferred',json.dumps(result['transfer']))


if __name__=='__main__':main()
