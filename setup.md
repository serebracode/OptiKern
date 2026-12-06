# OptiKern — Development Setup

## Requirements
- The frozen 46-sample benchmark used Python 3.9.6 (`docs/benchmarks/corpus46-protocol.json`); the tests need the packages in `requirements-research.txt`.
- Glyphs 3 or newer with the Vanilla module, for the window script only.
- The numerical worker runs in the repository's `.venv`, not in Glyphs' own Python.

## Project Structure

optikern/
  directional_field.py    pair model, exact staged search, field cache
  font_policy.py           fixed-pitch policy
  strength.py              strength blend
  test_output.py           transactional pair writes to the test font
  progress.py              JSON-line progress transport
  settings.py              defaults for the Glyphs test build
  side_classes.py          geometry-first side-class planner
  local_geometry.py        script-neutral local descriptors
  shape_complexity.py      multiscale shape and negative-space descriptors

experiments/
  glyphs_worker.py         numerical worker started by the Glyphs script
  font_benchmark.py        pair benchmark for one compiled font
  corpus_benchmark.py      batch runner for a font directory
  frozen_corpus.py         exact-corpus runner with hash checks
  evaluate_corpus.py       family-held-out evaluation of the movement weight
  staged_benchmark.py      staged versus exhaustive search comparison
  class_inventory.py       side-group inventory for compiled fonts
  frozen_groups.py         group inventory for the frozen corpus
  multiscript_probe.py     smoke test on arbitrary encoded pairs

glyphs_scripts/
  OptiKern_preview.py      Glyphs window script

docs/                     model notes and frozen benchmark records
tests/                    unit tests; no Glyphs required

## Test

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -v

`ruff check .` reports syntax errors, undefined names and unused imports. The workflow in `.github/workflows/tests.yml` runs both on macOS and Linux.
