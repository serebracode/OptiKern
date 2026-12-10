"""Frozen independent OFL comparison: baseline versus E12, no fitting."""
import argparse,hashlib,json,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import ImageFont
import uharfbuzz as hb
from experiments.font_benchmark import render_pair
from optikern.directional_field import Config,PairModel,PairInputError,NoSafePlacementError
from optikern.equidistant_field import EquidistantFieldPairModel
from optikern.strength import quantize_kerning


def one(job):
    entry,folder=job;path=folder/entry['file'];start=time.monotonic()
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Frozen font hash mismatch')
    with TTFont(path) as tt:
        if tt['head'].unitsPerEm!=entry['upm']:raise ValueError('UPM mismatch')
        cmap=tt.getBestCmap()
        if any(not all(ord(c) in cmap for c in pair) for pair in entry['available_pairs']):raise ValueError('Pair inventory changed')
    upm=entry['upm'];size=80
    font=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    hbfont=hb.Font(hb.Face(path.read_bytes()));hbfont.scale=(upm,upm)
    def advance(text,kern):
        buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties()
        hb.shape(hbfont,buf,{'kern':kern,'liga':False,'clig':False})
        return sum(p.x_advance for p in buf.glyph_positions)
    def render(pair):
        return render_pair(font,pair,size,advance=advance(pair[0],False)*size/upm,raqm=False)
    cfg=Config(sigmas=(size/16,size/8),movement_weight=2.)
    classes={'baseline':PairModel,'equidistant':EquidistantFieldPairModel};references={}
    for variant,model in classes.items():
        references[variant]={}
        for pair in ('HH','nn'):
            masks,band=render(pair)
            reference=model(*masks,band,[0],cfg).measure(0)
            if reference is None or reference.energy<=0:raise ValueError('Invalid reference '+pair)
            references[variant][pair]=reference
    rows=[];shifts=range(-19,13)
    for pair in entry['available_pairs']:
        if pair in ('HH','nn'):continue
        masks,band=render(pair)
        author=(advance(pair,True)-advance(pair,False))*1000/upm
        refkey='nn' if pair.islower() else 'HH'
        row={'pair':pair,'author':author,'predictions':{}}
        for variant,model in classes.items():
            try:
                kernel=model(*masks,band,shifts,cfg)
                shift,_,_=kernel.fit(references[variant][refkey])
                raw=shift*1000/size
                row['predictions'][variant]={'raw':raw,'boundary':shift in (-19,12),
                    'strengths':{str(s):quantize_kerning(raw*upm/1000*s/100)*1000/upm for s in (35,89,100)}}
            except (PairInputError,NoSafePlacementError) as e:
                row['predictions'][variant]={'error':str(e)}
        rows.append(row)
    return {'family':entry['family'],'category':entry['category'],'weight':entry['weight'],
        'file':entry['file'],'sha256':entry['sha256'],'upm':upm,'rows':rows,
        'seconds':time.monotonic()-start}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--font-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--workers',type=int,default=3);args=p.parse_args()
    manifest=json.loads(args.manifest.read_text());started=time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fonts=[]
        for font in pool.map(one,[(item,args.font_dir) for item in manifest['fonts']]):
            fonts.append(font);print(font['file'],len(font['rows']),'scored',flush=True)
    result={'manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        'font_count':len(fonts),'wall_seconds':time.monotonic()-started,'fonts':fonts,
        'limits':['No coefficient fitting on these fonts.','Pillow BASIC raster and HarfBuzz author pair advances; not native Glyphs rendering.',
                  'Author kerning is an empirical proxy, not a visual ground truth.']}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=='__main__':main()
