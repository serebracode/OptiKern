# Native precision layer — 2026-12-08

## Scope and deployment decision

This work separates numerical representation from the unresolved perception
objective. The new backend is opt-in research code for Test text. The installed
binary/default behavior is not replaced by a claimed new visual model. Whole
font coverage is not implemented. Both normal production modes continue using
the same binary backend unless an explicit experimental text flag is set.
No claim is made that Charot AVA/ATA now matches the user's preference.

## Why rounding was insufficient

The original shift grid at size 80/UPM1000 has 12.5-unit intervals. Rounding its
output to an integer does not recover the geometry lost by binary thresholding
or the positions between grid points. Raising the entire field grid would
increase every convolution and interaction calculation.

The prototype keeps the field grid at size 80 but constructs an area-coverage
raster from native completeBezierPath outlines. Temporary AppKit bitmap
contexts render copied paths; user paths are not transformed. Supersamples are
pooled into coarse-cell fractional coverage. The vector-raster adapter and
external numerical code are separate because Glyphs does not provide NumPy.

Native implementation references:
[Apple bitmap drawing guide](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/CocoaDrawingGuide/Images/Images.html),
[NSGraphicsContext bitmap destination](https://developer.apple.com/documentation/appkit/nsgraphicscontext/init%28bitmapimagerep%3A%29?language=objc).
These document the APIs, not a theory of typographic perception.

## E07 — coverage rather than a binary threshold

Let A,B be coarse-cell coverage in [0,1]. Preserve it through the field
construction rather than converting every positive fraction to black. The
observed white weighting becomes `(1-A)*(1-B)`. This is a declared mean-field
reconstruction: products of cell averages are not exact integrals of products.
All nonzero coverage is used for conservative coarse support/collision checks.
It can reject a placement that finer outline geometry would accept. This is
not a continuous-outline collision guarantee.

Full contours still generate the directional fields. No glyph-name switches,
IQR gates, new letter classes or learned pair constants are added. The field
objective, movement penalty, reference choices and all coefficients stay the
same. Inference still ignores existing source kerning.

The first uniform, non-antialiased subgrid implementation was insufficient:
4x and 8x sampling occasionally agreed, then 16x changed the optimum by more
than ten units. This failed version is retained as evidence, not silently
reported as convergence. Enabling native AppKit antialiasing on the fine
bitmap strongly reduced this sampling dependence in the tested cases.

[Initial native checks](native-coverage-check.json),
[non-antialiased refinement](native-coverage-refined.json),
[16x follow-up](native-coverage16-refined.json),
[Startup antialias isolation](native-coverage-antialias.json).

An earlier compiled-CFF/Pillow coverage-only ablation is also retained:
[authored-coverage4.json](authored-coverage4.json). It predates local unit
refinement and is not a native Glyphs result or the released model.

## E08 — local refinement in font units

After the exact original coarse search, linearly reconstruct the translated
right field and right coverage between adjacent integer raster positions.
Both endpoint support placements must be safe. Translation of weighted fields
uses the same linear operator. Recompute the full objective on integer font
units within one coarse pixel of the coarse optimum, with deterministic tie
breaking. This is a local numerical refinement, not a certified global
fractional-position optimum and not exact analytic Bezier integration.

The output is already an integer at full strength. Strength blends this raw
unit value, rounds the final value, and rechecks its neighboring sampled
placements. Raw fractional-pixel positions are never truncated to integers
when reusing a result. Changing Strength does not rerun fitting or rebuild
Gaussian fields; only geometry is checked.

Coverage fields are cached under exact float-coverage keys, separate from
binary keys, with both key buffers and field buffers in the byte budget.
Cache/uncached comparisons are tested numerically. A complete frozen binary
rerun preserves all 1399 old optima across 46 fonts:
[parity result](coverage-binary-parity46.json).

## E09 — sampling-review gate

For an explicitly verified text job, prepare all reference and pair masks at
4x, 8x, 16x. Fit the same objective at each level, using the corresponding
reference masks. The primary result is 8x, not an average of disagreeing
answers. Require the total range of raw unit estimates to be at most one font
unit; otherwise hold the pair for review. Boundary optima also remain held.
A held pair remains held when Strength changes. Progress covers coarse fitting,
local refinement and the three verification passes.

The one-unit tolerance comes from output precision, not a perceptual law.
Agreement at tested levels is an a posteriori consistency observation, never
an error certificate or a promise of agreement with infinite resolution.
Two agreeing levels alone are explicitly not a three-level qualification.

## Native evidence

All captures in these reports were made inside Glyphs 3.5 through its native
complete outlines, not by opening a screenshot or substituting a compiled-font
renderer. Numerical evaluation runs in the external worker. Private raster
captures are not committed; only derived predictions and metadata are stored.

### Frozen fonts

Every one of the 46 frozen compiled samples was imported quietly into Glyphs,
rendered, checked for unchanged source kerning and closed without saving.
The requested pairs were HH, nn, AV, VA, AT, TA, HO, OH, no, oo. HH/nn are
references, leaving 8 scored positions per font: **368** numerical cases.
This is not a native rerun of the older 1399-observation pair inventory.
Monospaced/shaping-excluded samples remain diagnostics, not authorization to
apply optical kerning to them.

| Method, 4x versus 8x, locally refined | Within 1 unit | Exactly equal | Mean absolute difference | Maximum |
|---|---:|---:|---:|---:|
| Point subsampling without antialias | 348/368 | 328/368 | .617 | 25 |
| AppKit antialiased coverage | 368/368 | 365/368 | .0082 | 1 |

[Without antialias](native-coverage46-refined.json) /
[with antialias](native-coverage46-antialias.json).
Only two levels were compared over this complete set; it is not the full
three-level review gate for all 46 samples.

### Authored families and Charot

Native checks span Founder, Startup, Taler (nine masters) and Charot (one
master). The initial non-antialiased dataset contains 80 scored cases. The
antialiased three-level check contains **71** cases: Startup's isolation run
uses fewer pairs. Do not compare pooled accuracy between different inventories.
All 71 three-level estimates span at most one font unit.
[Three-level native results](native-coverage-authored-aa.json).

On Charot, all three sampling levels return the same raw results: AV=-88,
VA=-75, AT=-150, TA=-175. These remain different from the user's target values
(AV=-100, VA=-80, AT=-110, TA=-120 at the chosen preview density). Numerical
stability is now distinguishable from the still-wrong balance between forms.

## Native UI checks and source protection

A detached QA copy, with no source filepath, was used in Glyphs. Checked:

- experimental text Calculate and separate test-font preview;
- Strength 0,35,89,100 and zero/model comparison;
- Test text Apply guard;
- ordinary binary Whole font on seven exporting QA glyphs / 49 combinations;
- Apply only to that detached QA copy, its QA backup, and Cancel;
- three-level verified coverage through the actual panel/worker path.

The original Charot fingerprint stayed unchanged. Founder/Startup/Taler were
opened without windows only when not already open, then closed without saving.
All QA windows/fonts were closed at the end; the original Charot remained open.
The ordinary whole-font test is not a claim that the new coverage backend is
implemented for full-font classes.
[Native UI record](native-precision-ui.json).

## Reproduction

`glyphs_scripts/native_coverage_check.py` collects private native inputs with
explicit pairs, sampling levels and antialias flags. Keep the resulting raster
JSON outside the repository. `experiments.native_coverage_benchmark` evaluates
those captures without accessing Glyphs. Inputs are research datasets, not
saved solver stages or production resume checkpoints. For compiled-font-only
ablation, `experiments.authored_font_benchmark --kernel coverage --sampling 4`
retains the independent Pillow renderer and is labelled accordingly.

For actual UI QA, the workspace modules were loaded under isolated QA module
names to avoid stale installed Python imports. Default production modules were
not globally reloaded and no plugin was restarted. This is a technical check,
not the user's aesthetic approval. A user comparison is still required once
a new perception objective produces a defensible result across shapes/styles.
