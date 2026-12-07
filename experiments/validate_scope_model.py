"""Check preweighted orientation mixing against every frozen pair prediction."""
import argparse,json,os,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from experiments.frozen_corpus import validate_entries


def one(job):
    import optikern.directional_field as field
    from optikern.scope_model import ScopePairModel
    field.PairModel=ScopePairModel
    from experiments.staged_benchmark import one as audit
    return audit(job)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path);parser.add_argument('baseline',type=Path)
    parser.add_argument('--font-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:parser.error('workers must be positive')
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    entries=json.loads(args.manifest.read_text());validate_entries(entries)
    previous={r['historical_label']:r for r in json.loads(args.baseline.read_text())}
    jobs=[(e,previous[e['historical_label']],args.font_dir,True,False) for e in entries]
    started=time.monotonic();rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(one,job) for job in jobs]):
            row=future.result();rows.append(row)
            print(len(rows),row['historical_label'],len(row['prediction_changes']),flush=True)
    result={'samples':len(rows),'pairs':sum(r['pairs'] for r in rows),
            'prediction_changes':sum(len(r['prediction_changes']) for r in rows),'seconds':time.monotonic()-started,'per_font':rows}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print({k:v for k,v in result.items() if k!='per_font'})
    if result['prediction_changes']:raise SystemExit(1)


if __name__=='__main__':main()
