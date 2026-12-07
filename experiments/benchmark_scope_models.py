"""Paired same-corpus, fresh-process timing of the old and current scope kernels."""
import argparse,json,os,re,subprocess,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from experiments.frozen_corpus import validate_entries


def initialize(mode,before_source):
    import optikern.directional_field as field
    if mode=='before':
        namespace={'__name__':'scope_kernel_before_benchmark'}
        exec(compile(before_source,'<before-scope-kernel>','exec'),namespace)
        field.PairModel=namespace['ScopePairModel']
    else:
        from optikern.scope_model import ScopePairModel
        field.PairModel=ScopePairModel


def one(job):
    from experiments.staged_benchmark import one as audit
    return audit(job)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--before-ref',default='5a8439e')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.workers<1 or not re.fullmatch('[a-fA-F0-9]{7,40}',args.before_ref):parser.error('Invalid worker count or commit hash')
    root=Path(__file__).resolve().parents[1]
    before=subprocess.check_output(['git','show',args.before_ref+':optikern/scope_model.py'],cwd=root,text=True)
    manifest=json.loads((root/'docs/benchmarks/corpus46-manifest.json').read_text());validate_entries(manifest)
    baseline={r['historical_label']:r for r in json.loads((root/'docs/benchmarks/corpus46-results.json').read_text())}
    jobs=[(e,baseline[e['historical_label']],args.font_dir,True,False) for e in manifest]
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[key]='1'
    result={'before_ref':args.before_ref,'samples':len(jobs),'workers':args.workers,'runs':{}}
    for mode in ('before','after'):
        start=time.monotonic()
        with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,initargs=(mode,before)) as pool:
            rows=list(pool.map(one,jobs))
        seconds=time.monotonic()-start
        result['runs'][mode]={'seconds':seconds,'pairs':sum(r['pairs'] for r in rows),
                              'prediction_changes':sum(len(r['prediction_changes']) for r in rows),'per_font':rows}
        print(mode,{k:v for k,v in result['runs'][mode].items() if k!='per_font'},flush=True)
    result['speedup']=result['runs']['before']['seconds']/result['runs']['after']['seconds']
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('speedup:',result['speedup'],flush=True)
    if any(r['prediction_changes'] for r in result['runs'].values()):raise SystemExit(1)


if __name__=='__main__':main()
