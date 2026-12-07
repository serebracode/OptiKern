"""Paired original/kerning-cleared audit of the production worker on frozen fonts.

Temporary font copies only. No retuning, solver checkpoints, or font writes
outside a temporary directory. Final JSON retains pair-level author comparisons.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import statistics
import tempfile
import time

import numpy as np
from PIL import ImageFont
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from experiments.font_benchmark import PAIRS, render_pair
from experiments.frozen_corpus import validate_entries
from experiments.glyphs_worker import solve
from optikern.settings import DEFAULT_STRENGTH, MOVEMENT_WEIGHT, RASTER_SIZE

CONTROLS={'HH','nn','НН'}


def clear_kerning(source, destination):
    """Disable only kern/vkrn features, preserving other GPOS and glyph data."""
    with TTFont(source, recalcTimestamp=False) as font:
        if 'kerx' in font:raise ValueError('AAT kerx removal is not implemented')
        removed={'legacy_kern': 'kern' in font, 'gpos_features': []}
        if 'kern' in font:del font['kern']
        if 'GPOS' in font and font['GPOS'].table.FeatureList:
            for record in font['GPOS'].table.FeatureList.FeatureRecord:
                if record.FeatureTag in ('kern','vkrn'):
                    removed['gpos_features'].append(record.FeatureTag)
                    record.Feature.LookupListIndex=[]
                    record.Feature.LookupCount=0
            # Variable feature substitutions need separate treatment; frozen
            # corpus entries are static instances, so reject rather than guess.
            if getattr(font['GPOS'].table,'FeatureVariations',None):
                raise ValueError('GPOS feature variations are not supported')
        font.save(destination)
    return removed


def shape(path):
    face=hb.Face(Path(path).read_bytes());font=hb.Font(face);font.scale=(face.upem,face.upem)
    def run(text,kern):
        buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties()
        hb.shape(font,buf,{'kern':kern,'liga':False,'clig':False})
        return [(g.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
                for g,p in zip(buf.glyph_infos,buf.glyph_positions)]
    return face.upem,run


def inputs(path, pairs):
    upm,shaper=shape(path)
    font=ImageFont.truetype(str(path),RASTER_SIZE,layout_engine=ImageFont.Layout.BASIC)
    def item(pair):
        advance=sum(p[1] for p in shaper(pair[0],False))*RASTER_SIZE/upm
        masks,band=render_pair(font,pair,RASTER_SIZE,advance=advance,raqm=False)
        return {'names':list(pair),'reference':'lower' if all(c.islower() for c in pair) else 'cap',
                'band':list(band),'masks':masks}
    return {'size':RASTER_SIZE,'upm':upm,'strength':DEFAULT_STRENGTH,'movement_weight':MOVEMENT_WEIGHT,
            'references':{'cap':item('HH'),'lower':item('nn')},'pairs':[item(p) for p in pairs]}


def same_inputs(a,b):
    for key in ('size','upm','strength','movement_weight'):
        if a[key]!=b[key]:return False
    left=list(a['references'].values())+a['pairs'];right=list(b['references'].values())+b['pairs']
    if len(left)!=len(right):return False
    return all(x['names']==y['names'] and x['reference']==y['reference'] and x['band']==y['band']
               and all(np.array_equal(m,n) for m,n in zip(x['masks'],y['masks'])) for x,y in zip(left,right))


def metrics(rows):
    rows=[r for r in rows if r['pair'] not in CONTROLS and r.get('model') is not None]
    if not rows:return None
    return {'pairs':len(rows),'model_mae_per_1000':statistics.mean(abs(r['model_per_1000']-r['author_per_1000']) for r in rows),
            'zero_mae_per_1000':statistics.mean(abs(r['author_per_1000']) for r in rows)}


def one(entry,directory):
    started=time.monotonic();path=directory/entry['file']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Hash mismatch: '+path.name)
    with TTFont(path) as tt:
        cmap=tt.getBestCmap();style=tt['name'].getDebugName(2)
        pairs=[p for p in PAIRS if all(ord(c) in cmap for c in p)]
    with tempfile.TemporaryDirectory(prefix='optikern-nokern-') as tmp:
        cleared=Path(tmp)/path.name;removed=clear_kerning(path,cleared)
        upm,original=shape(path);_,stripped=shape(cleared)
        disabled_changes=[p for p in pairs if original(p,False)!=stripped(p,False)]
        residual=[p for p in pairs if stripped(p,True)!=stripped(p,False)]
        active=[p for p in pairs if original(p,True)!=original(p,False)]
        before=inputs(path,pairs);after=inputs(cleared,pairs)
        identical_inputs=same_inputs(before,after)
        first=solve(before);second=solve(after)
        prediction_changes=[];rows=[]
        for pair,a,b in zip(pairs,first['pairs'],second['pairs']):
            if a!=b:prediction_changes.append(pair)
            author=sum(p[1] for p in original(pair,True))-sum(p[1] for p in original(pair,False))
            value=b.get('value')
            rows.append({'pair':pair,'author':author,'author_per_1000':author*1000/upm,
                         'model':value,'model_per_1000':None if value is None else value*1000/upm,
                         'raw_model':b.get('raw_value'),'error':b.get('error'),
                         'boundary':b.get('boundary'),'raster_safe':b.get('scaled_raster_check')})
    return {'label':entry['historical_label'],'family':entry['family_key'],'mode':entry['historical_mode'],
            'weight':entry.get('weight_class'),'italic':entry.get('italic'),'style':style,'sha256':entry['sha256'],
            'upm':upm,'removed':removed,'pairs':len(pairs),'pairs_with_author_kerning':len(active),
            'disabled_shaping_changes':disabled_changes,'remaining_kern_effects':residual,'identical_inputs':identical_inputs,
            'prediction_changes':prediction_changes,'rows':rows,'metrics':metrics(rows),
            'seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=Path('docs/benchmarks/corpus46-manifest.json'))
    parser.add_argument('--font-dir',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.workers<1:parser.error('workers must be positive')
    entries=json.loads(args.manifest.read_text());validate_entries(entries)
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    started=time.monotonic();rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(one,e,args.font_dir) for e in entries]
        for future in as_completed(futures):
            row=future.result();rows.append(row)
            print(f"{len(rows)}/{len(entries)} {row['label']}: {len(row['prediction_changes'])} changed predictions",flush=True)
    rows.sort(key=lambda r:r['label'])
    failures=[r['label'] for r in rows if not r['identical_inputs'] or r['prediction_changes']
              or r['disabled_shaping_changes'] or r['remaining_kern_effects']]
    proportional=[p for f in rows if f['mode']=='proportional' for p in f['rows']]
    result={'samples':len(rows),'families':len({r['family'] for r in rows}),'pairs':sum(r['pairs'] for r in rows),
            'active_kern_pairs':sum(r['pairs_with_author_kerning'] for r in rows),'failed_fonts':failures,
            'fonts_with_active_kerning':sum(r['pairs_with_author_kerning']>0 for r in rows),
            'pair_errors':sum(p['error'] is not None for r in rows for p in r['rows']),
            'boundary_pairs':sum(bool(p['boundary']) for r in rows for p in r['rows']),
            'unsafe_pairs':sum(p['raster_safe'] is False for r in rows for p in r['rows']),
            'strength':DEFAULT_STRENGTH,'movement_weight':MOVEMENT_WEIGHT,'size':RASTER_SIZE,
            'proportional':metrics(proportional),'wall_seconds':time.monotonic()-started,'per_font':rows,
            'limits':['Production worker, Pillow BASIC silhouettes and HarfBuzz advances; not a native Glyphs raster audit.',
                      'Fixed parameters already selected using author kerning; this checks input independence, not independence of tuning.',
                      'Curated supported pairs only; mono samples are numerical diagnostics and excluded from proportional quality metrics.',
                      'Author agreement is not a perceptual quality test. All values are absolute corrections from unkerned advances.']}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in ('per_font','limits')},indent=2))
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
