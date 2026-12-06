"""Measure candidate group counts for exactly the frozen model corpus."""
import argparse,hashlib,json,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed


def one(entry,directory):
    from experiments.class_inventory import inventory
    path=directory/entry['file']
    base={'historical_label':entry['historical_label'],'sha256':entry['sha256']}
    try:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Hash mismatch')
        p=inventory(str(path),128,12,1,True)
        return {**base,'status':'ok','summary':p['summary'],'seconds':p['seconds'],
                'skipped_glyphs':len(p['skipped']),'detail_candidates':len(p['detached_detail_candidates'])}
    except Exception as exc:return {**base,'status':'failed','error':str(exc)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path)
    p.add_argument('--font-dir',required=True,type=Path);p.add_argument('--output',type=Path,default=Path('group-results.json'))
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
    entries=json.loads(a.manifest.read_text());results=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for future in as_completed([pool.submit(one,e,a.font_dir) for e in entries]):
            r=future.result();results.append(r)
            a.output.write_text(json.dumps(sorted(results,key=lambda x:x['historical_label']),ensure_ascii=False,indent=2))
            print(f"{len(results)}/{len(entries)} {r['historical_label']}: {r['status']}",flush=True)
    if any(r['status']!='ok' for r in results):raise SystemExit(1)
