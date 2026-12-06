#!/bin/bash
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m venv "$repo_dir/.venv"
"$repo_dir/.venv/bin/python" -m pip install -r "$repo_dir/requirements-research.txt"
glyphs_scripts="$HOME/Library/Application Support/Glyphs 3/Scripts/OptiKern"
mkdir -p "$glyphs_scripts"
# A launcher preserves __file__ inside the repo and therefore its venv lookup.
launcher_path="$glyphs_scripts/OptiKern.py"
"$repo_dir/.venv/bin/python" - "$repo_dir" "$launcher_path" <<'PY'
from pathlib import Path
import sys
root, target = map(Path, sys.argv[1:])
script = root / 'glyphs_scripts' / 'OptiKern_preview.py'
Path(target).write_text('# MenuTitle: OptiKern — Arnheim Kerning Test\n'
                        'import runpy\nrunpy.run_path('+repr(str(script))+', run_name="__main__")\n')
PY
printf 'OptiKern installed. In Glyphs install Vanilla via Plugin Manager, then reload Scripts.\n'
