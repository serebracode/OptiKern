# OptiKern — Arnheim Kerning Test

An experimental optical-kerning instrument for Glyphs 3. It treats contours as
directional visual fields and compares spacing against measured references.
Arnheim's ideas motivate the model; this numerical formula is an implementation
hypothesis, not a formula established by Arnheim.

## Install

Run `scripts/install-glyphs.command`. The installer copies the tool into
`~/Library/Application Support/OptiKern/app`, creates its external Python
environment and adds **Script → OptiKern → OptiKern — Arnheim Kerning Test**.
Vanilla must be installed in Glyphs. Hold Option and choose **Script → Reload
Scripts** after the first installation. The installed tool is independent of
the checkout. Run the installer again to update it.

## Use

1. Open a source font and launch OptiKern. A multi-master font shows a master
   selector; a single-master font omits that row.
2. For a quick trial, use **Test text**, enter a paragraph and click **Calculate**.
   Only unique adjacent pairs in that text are calculated; Apply is unavailable.
   Change the panel text and recalculate to test other pairs.
   Choose **Whole font** for a complete result. Its eligible exported inventory is scanned,
   including letters, proportional figures, punctuation, symbols, unencoded
   alternates and ligatures.
3. The tool builds independently prefixed left/right classes (`OK_` temporarily)
   and computes their combinations from zero. Only used classes are assigned. A separate test font opens when
   the result is ready. Type arbitrary text from that inventory in native Edit
   View; calculation is not limited to a previously entered sample.
4. Change **Strength** and compare **No kerning / Model**. The floating panel
   stays available above document windows; the same test tab is updated.
5. Click **Apply** to replace the selected source master's LTR kerning with the
   new result and assign its classes. A source backup is saved first. The source
   is edited in memory; save it in Glyphs to retain the changes. There is no
   existing-kerning refinement or additive mode.

Source contours and advances are not changed. Before Apply, neither source
kerning nor source groups are changed. Changes to source geometry, kerning,
groups or features after calculation require recalculation before Apply.
Other masters' effective inherited kerning is preserved when source groups
are split/renamed. **Apply always applies the model**, even if the comparison
switch is currently showing the zero baseline.

[Russian instructions](docs/testing-ru.md) ·
[Compact panel](docs/compact-glyphs-panel.md) ·
[Diacritics and eligibility policy](docs/kerning-eligibility.md)

The default kernel now disables the conditional corridor correction (weight 0).
It remains reproducible as a research ablation. Two further visible-space
variants were tested on all 46 samples and rejected for deployment.
[Research register, mathematics and decisions](docs/research/README.md).

## Calculation and limits

Each glyph is rasterized once. Representative classes use existing group seeds,
aligned base components, then geometric candidates for remaining sides. Class
values are estimates, not proven equivalences of the nonlocal field model.
Full outlines, including diacritics, guard every member combination. A risky
inherited value triggers a separately fitted glyph exception; unresolved values
get explicit zero exceptions rather than suppressing the entire base group.

The worker uses up to seven processes on an eight-core machine and avoids BLAS
thread oversubscription. Progress and Cancel remain in the same compact panel;
there are no saved solver stages or resume checkpoints. Strength reuses raw
optima and checks scaled placements, fitting newly necessary exceptions only.
Large inventories can still require a long calculation. This is a functional
whole-font test build, not a claim of production-speed autokerning.

Combining marks, controls, empty/nonpositive advances, tabular figures and
specialized fixed-width layouts have separate policies. Unsupported shaping
and directions are reported, not silently handled as ordinary LTR pairs.
Raster safety is approximate; it is not a continuous-outline guarantee. The
current references remain H/H or Н/Н and n/n or н/н; a configurable multi-pair
metrics-calibration system is not part of this interface revision.

The unchanged numerical grid has a frozen 46-font regression corpus. The new
orientation-mixing reuse preserves all 1,399 recorded optima:
[validation](docs/benchmarks/scope-mixing46-validation.json). This is not a
validation of all possible class/member combinations or perceptual quality.
Some fonts remain worse than simpler baselines; see the
[corpus report](docs/benchmarks/corpus46-report.md).
[Font sources and exact test inputs](docs/research/font-sources.md) are indexed
for replay by other agents.

## Development

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -v
.venv/bin/ruff check .
```

[Setup](setup.md) · [Model](docs/directional-field-equilibrium.md) ·
[Class design](docs/kerning-workflow-and-classes.md) ·
[Native validation](docs/native-glyphs-validation.md)

The finite-support field intersection and deferred orientation products reduced
the same four-process 46-font run from 43.69 to 19.33 seconds (2.26x), with zero
changes in 1,399 recorded optima. This timing is not a full Charot calculation:
[paired benchmark](docs/benchmarks/scope-roi-benchmark.json).
