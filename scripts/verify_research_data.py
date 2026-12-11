"""Verify the external, private research-data archive by SHA-256."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, required=True)
    args = parser.parse_args()
    root = args.data_dir.resolve()
    manifest = json.loads((root / 'SHA256-MANIFEST.json').read_text())['files']
    for relative, expected in manifest.items():
        path = root / relative
        if not path.is_file() or path.stat().st_size != expected['bytes']:
            raise SystemExit('Missing or changed size: ' + relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256']:
            raise SystemExit('Changed SHA-256: ' + relative)
    print(f'Verified {len(manifest)} private research files in {root}')


if __name__ == '__main__':
    main()
