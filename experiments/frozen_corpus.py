"""Run exactly a declared corpus; reject silently substituted font binaries.

python -m experiments.frozen_corpus manifest.json --font-dir /path/to/fonts \
    --output results.json --workers 4
Manifest is a list of entries with historical_label, file, sha256 and optional
historical_mode. No download or font mutation. Results checkpoint after each font.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
from experiments.corpus_benchmark import run_one


def evaluate(entry, directory, size):
    path=directory/entry['file']
    base={'historical_label':entry['historical_label'],'historical_mode':entry.get('historical_mode')}
    try:
        actual=hashlib.sha256(path.read_bytes()).hexdigest()
        if actual!=entry['sha256']:
            return {**base,'status':'hash_mismatch','expected':entry['sha256'],'actual':actual}
        result=run_one(path,size)
        result['path']=path.name
        return {**result,**base}
    except Exception as exc:
        return {**base,'status':'failed','error':f'{type(exc).__name__}: {exc}'}



def validate_entries(entries):
    if not entries or len({x['historical_label'] for x in entries})!=len(entries):
        raise ValueError('Empty or duplicate corpus labels')
    if len({x['sha256'] for x in entries})!=len(entries):
        raise ValueError('Duplicate corpus binaries: verify sample styles')
    for entry in entries:
        if 'italic' in entry and entry['italic'] != entry['historical_label'].endswith('Italic'):
            raise ValueError('Italic style mismatch: '+entry['historical_label'])
        if 'Bold' in entry['historical_label'] and entry.get('weight_class',700)!=700:
            raise ValueError('Bold weight mismatch: '+entry['historical_label'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('frozen-results.json'))
    p.add_argument('--workers',type=int,default=4);p.add_argument('--size',type=int,default=80)
    a=p.parse_args()
    entries=json.loads(a.manifest.read_text())
    try:validate_entries(entries)
    except ValueError as exc:p.error(str(exc))
    if a.workers<1 or a.size<16:p.error('Invalid workers or resolution')
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    results=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(evaluate,e,a.font_dir,a.size) for e in entries]
        for future in as_completed(futures):
            row=future.result();results.append(row)
            temp=a.output.with_suffix(a.output.suffix+'.tmp')
            temp.write_text(json.dumps(sorted(results,key=lambda x:x['historical_label']),ensure_ascii=False,indent=2))
            temp.replace(a.output)
            print(f"{len(results)}/{len(entries)} {row['historical_label']}: {row['status']}",flush=True)
    if any(r['status']!='ok' for r in results):raise SystemExit(1)

if __name__=='__main__':main()
