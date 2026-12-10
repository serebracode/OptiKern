"""Frozen 46-font soft opposing-gradient attention ablation, fixed sharpness 4."""
import argparse,json,os,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.frozen_corpus import validate_entries


def initialize():
    import optikern.directional_field as field
    from optikern.opposing_gradient_field import OpposingGradientFieldPairModel
    field.PairModel=OpposingGradientFieldPairModel


def one(job):
    from experiments.staged_benchmark import one as audit
    return audit(job)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'docs/benchmarks/corpus46-manifest.json').read_text());validate_entries(manifest)
    baseline={r['historical_label']:r for r in json.loads((root/'docs/benchmarks/corpus46-results.json').read_text())}
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
    start=time.monotonic();fonts=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=initialize) as pool:
        jobs=[(e,baseline[e['historical_label']],a.font_dir,True,True) for e in manifest]
        for entry,result in zip(manifest,pool.map(one,jobs)):
            changes={r['pair']:r['actual'] for r in result['prediction_changes']}
            rows=[{'pair':r['pair'],'author':r['native'],'old':r['movement_trials']['2.0'],
                   'new':changes.get(r['pair'],r['movement_trials']['2.0'])}
                  for r in baseline[entry['historical_label']]['rows'] if 'movement_trials' in r]
            from fontTools.ttLib import TTFont
            with TTFont(a.font_dir/entry['file']) as font:upm=font['head'].unitsPerEm
            fonts.append({'upm':upm,'family':entry['family_key'],'name':entry['historical_label'],'mode':entry['historical_mode'],'rows':rows})
            print(len(fonts),entry['historical_label'],len(changes),'changes',flush=True)
    from optikern.strength import quantize_kerning
    rows=[(r,f['upm']) for f in fonts if f['mode']=='proportional' for r in f['rows'] if r['pair'] not in ('HH','nn','НН')]
    scores={str(s):{variant:sum(abs(quantize_kerning(r[variant]['raw']*upm/1000*s/100)*1000/upm-r['author']) for r,upm in rows)/len(rows)
                   for variant in ('old','new')} for s in (35,89,100)}
    a.output.write_text(json.dumps({'samples':len(fonts),'pairs':sum(len(f['rows']) for f in fonts),'seconds':time.monotonic()-start,
        'proportional_scored_pairs':len(rows),'integer_output_mae':scores,'fonts':fonts,
        'limits':['Only soft attention weighting changed; full field generators and original safety constraints retained.',
                  'Equidistance plus gradient opposition is one ElectricBubble-inspired hypothesis, not the complete method.',
                  'All parameters unchanged; no glyph names or class labels switch the model.',
                  'Same corpus previously used in development, not new independent validation.',
                  'Progress audited; staged/exhaustive equality is tested separately, not certified for every report row.']},ensure_ascii=False,indent=2))
    print(scores,flush=True)


if __name__=='__main__':main()
