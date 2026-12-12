"""Paired 80px and 160px comparison of the field model on the fonts a 160px run covers.

python -m experiments.resolution_check results160.json results80.json \
    --font-dir /path/to/corpus46 --output resolution-check.json

Both results come from `experiments.frozen_corpus`, the first with `--size 160`.
Each font is compared with itself, so the paired rows differ only in raster size.
"""
import argparse, json, statistics
from pathlib import Path
from experiments.naive_baseline_benchmark import CONTROLS,PRODUCTION_WEIGHT,load,mae,quantized


def kerned_rows(results,font_dir):
    """Proportional pairs the author kerned, with the stored production and unpenalized raw corrections."""
    rows=[]
    for f in load(results,Path(font_dir),False):
        if f['historical_mode']!='proportional':
            continue
        for r in f['pairs']:
            if r['pair'] in CONTROLS or r['author']==0 or r.get('weights',{}).get(PRODUCTION_WEIGHT) is None:
                continue
            rows.append({'label':f['historical_label'],'pair':r['pair'],'author':r['author'],'upm':f['upm'],
                         'production':r['weights'][PRODUCTION_WEIGHT],'unpenalized':r['weights']['0.0'],
                         'mean_gap':r['mean_gap']})
    return rows


def best(rows,method):
    """Post-hoc best Strength and its error; the mean-gap rows are undefined where the rule has no value."""
    scored=[r for r in rows if r[method] is not None];values=quantized(scored,method)
    strength=min(range(101),key=lambda s:(mae(scored,values,s),s))
    return {'strength':strength,'mae':mae(scored,values,strength)}


def compare(results,results_160,font_dir):
    """The same kerned rows at both rasters, in the order of the 160px file."""
    fine=kerned_rows(results_160,font_dir);keys={(r['label'],r['pair']) for r in fine}
    coarse=[r for r in kerned_rows(results,font_dir) if (r['label'],r['pair']) in keys]
    index={(r['label'],r['pair']):r for r in coarse}
    out={'fonts_in_results':len(results_160),'fonts_with_kerned_pairs':len({r['label'] for r in fine}),
         'kerned_rows':len(fine),'raster':{}}
    for size,rows in ((80,coarse),(160,fine)):
        out['raster'][str(size)]={'production':best(rows,'production'),'unpenalized':best(rows,'unpenalized'),
                                  'mean_gap':best(rows,'mean_gap')}
    out['production_raw_changed']=sum(abs(r['production']-index[(r['label'],r['pair'])]['production'])>1e-9 for r in fine)
    out['mean_absolute_raw_change']=statistics.mean(abs(r['production']-index[(r['label'],r['pair'])]['production']) for r in fine) if fine else None
    out['limits']=['The fonts are those the 160px run contains; check the count before quoting it.',
                  'Every best Strength is post-hoc on these rows.',
                  'Binary threshold at both sizes; this is not the coverage backend.']
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('results_160',type=Path);p.add_argument('results',type=Path)
    p.add_argument('--font-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    data=lambda path:json.loads(path.read_text())
    result=compare(data(a.results),data(a.results_160),a.font_dir)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(result['fonts_in_results'],'fonts in the 160px results,',result['fonts_with_kerned_pairs'],'with kerned pairs,',
          result['kerned_rows'],'kerned rows; production raw value changed in',result['production_raw_changed'])
    for size,v in result['raster'].items():
        print(f"  {size}px: production {v['production']['mae']:.2f} at {v['production']['strength']}% | unpenalized {v['unpenalized']['mae']:.2f} at {v['unpenalized']['strength']}% | mean gap {v['mean_gap']['mae']:.2f} at {v['mean_gap']['strength']}%")


if __name__=='__main__':main()
