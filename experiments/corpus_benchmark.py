"""Batch-test a local OFL corpus with the existing kerning benchmark.

Run from repository root:
  python -m experiments.corpus_benchmark /path/to/font-directory --output results.json
Explicit files or directories are accepted. This program does not download,
redistribute, or alter fonts. Verify the license and provenance of input files.
Only the existing Latin/Cyrillic/Greek/symbol pair inventory is tested.
"""
import argparse
import contextlib
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path


def run_one(path,size):
    from fontTools.ttLib import TTFont
    from experiments.font_benchmark import benchmark
    started=time.monotonic()
    row={'path':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()}
    try:
        with TTFont(path) as tt:
            cmap=tt.getBestCmap() or {}
            row['font']=tt['name'].getDebugName(4)
            row['version']=tt['name'].getDebugName(5)
            row['fixed_pitch']=bool(tt['post'].isFixedPitch) if 'post' in tt else None
            row['license']=tt['name'].getDebugName(13)
            row['variable_default_only']='fvar' in tt
            if not all(ord(c) in cmap for c in 'Hn'):
                return {**row,'status':'unsupported reference glyphs'}
        with open(os.devnull,'w') as f, contextlib.redirect_stdout(f):
            data=benchmark(str(path),size)
        return {**row,**data,'seconds':round(time.monotonic()-started,3),'status':'ok'}
    except Exception as exc:
        return {**row,'status':'failed','error':f'{type(exc).__name__}: {exc}'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('paths',nargs='+',type=Path)
    p.add_argument('--size',type=int,default=80)
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--output',type=Path,default=Path('corpus-results.json'))
    args=p.parse_args()
    files=set()
    for path in args.paths:
        if path.is_file() and path.suffix.lower() in ('.ttf','.otf'):
            files.add(path.resolve())
        elif path.is_dir():
            files.update(f.resolve() for f in path.rglob('*') if f.is_file() and f.suffix.lower() in ('.ttf','.otf'))
        else:
            p.error(f'Not a supported font file or directory: {path}')
    if not files:p.error('No OTF or TTF files')
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
        os.environ[key]='1'
    results=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run_one,f,args.size) for f in sorted(files)]
        for future in as_completed(futures):
            row=future.result();results.append(row)
            print(row.get('font',row['path']),row['status'],flush=True)
            args.output.write_text(json.dumps(sorted(results,key=lambda r:r['path']),ensure_ascii=False,indent=2))
    print('Output:',args.output)


if __name__=='__main__':
    main()
