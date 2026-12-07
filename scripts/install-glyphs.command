#!/bin/bash
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
install_dir="${OPTIKERN_INSTALL_ROOT:-$HOME/Library/Application Support/OptiKern/app}"
# Keep the installed tool independent of temporary or moved development clones.
python3 - "$repo_dir" "$install_dir" <<'PY'
from pathlib import Path
import shutil
import sys
source, target = map(lambda value: Path(value).resolve(), sys.argv[1:])
if target == source or target in source.parents:
    raise SystemExit('Choose an install directory separate from the source checkout.')
target.mkdir(parents=True, exist_ok=True)
for name in ('optikern', 'experiments', 'glyphs_scripts'):
    shutil.copytree(source / name, target / name, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
shutil.copy2(source / 'requirements-research.txt', target / 'requirements-research.txt')
PY
python3 -m venv "$install_dir/.venv"
"$install_dir/.venv/bin/python" -m pip install -r "$install_dir/requirements-research.txt"
glyphs_scripts="$HOME/Library/Application Support/Glyphs 3/Scripts/OptiKern"
mkdir -p "$glyphs_scripts"
# A launcher preserves __file__ inside the repo and therefore its venv lookup.
launcher_path="$glyphs_scripts/OptiKern.py"
"$install_dir/.venv/bin/python" - "$install_dir" "$launcher_path" <<'PY'
from pathlib import Path
import sys
root, target = map(Path, sys.argv[1:])
script = root / 'glyphs_scripts' / 'OptiKern_preview.py'
Path(target).write_text('# MenuTitle: OptiKern — Arnheim Kerning Test\n'
                        'import runpy\nrunpy.run_path('+repr(str(script))+', run_name="__main__")\n')
PY
printf 'OptiKern installed in %s. In Glyphs install Vanilla via Plugin Manager, then reload Scripts.\n' "$install_dir"
