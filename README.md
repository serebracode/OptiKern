# OptiKern — Arnheim Kerning Test

A testable optical-kerning tool for Glyphs 3. The experimental model treats contours as directional visual fields, searching for balance relative to measured reference pairs. Rudolf Arnheim's ideas of visual balance and tension motivate the approach; the numerical formula is an implementation hypothesis, not a formula established by Arnheim.

## Install

Run `scripts/install-glyphs.command` (Terminal or double-click). It copies the tool into `~/Library/Application Support/OptiKern/app`, creates its Python environment, installs research dependencies and adds the OptiKern launcher to Glyphs 3's Script menu. Install **Vanilla** through Glyphs Plugin Manager. Hold Option and choose **Script → Reload Scripts**. Python 3 and network access are required for installation. The installed tool runs independently of the source checkout. Run the installer again to update it.

## Test in Glyphs

1. Open a source font and run **Scripts → OptiKern → OptiKern — Arnheim Kerning Test**.
2. Select a master or static instance; set Strength (default 35%). Choose a Mixed, Latin or Cyrillic sample, edit **Proof text**, or use **From active tab** to copy text from the source/test font. The reference requires H/H or Н/Н; lowercase n/n or н/н falls back explicitly to the capital reference.
3. Click **Calculate**. Only distinct adjacent pairs in that text are measured; spaces and line breaks separate words. Calculation controls appear when work starts and the spinner is hidden at rest. The progress bar shows the current phase, pair count and elapsed time. Cancel works during cooperative preparation and numerical calculation. See [progress behavior](docs/progress-ui.md).
4. The completed model opens automatically in a separate `OptiKern Test` font, showing the same proof text. Use **Original** and **Model preview** to compare in that tab. The floating panel stays above Glyphs document windows. Changing **Strength** automatically updates the same preview using cached raw optima and freshly checked scaled placements, without rerasterizing or refitting every pair.
5. To test another text, edit the field or type in the test tab and click **From active tab**, then **Calculate**. Unmeasured pairs in arbitrary new text have not been calculated. Save the test font separately if wanted. Source outlines, metrics, groups and kerning are preserved; only the target's Strength metadata is stored in the source.

Only successful, raster-safe results away from search limits can be previewed. Their raster safety is approximate, not a continuous-outline guarantee. Strength scales absolute model correction from unkerned advances (0% = no correction, 100% = model); it does not blend with existing author kerning. Original restores the author's pair records, including absent records and explicit zeros. Pair writes roll back if one fails. The preview uses the geometry snapshot measured at Calculate, even if the source changes afterwards.

## Current scope

This release is a **text-proofing instrument**, not a production whole-font autokerner. It supports static-instance geometry and source masters, numeric/JSON diagnostics, cancellation and native before/after preview on copies. Proofs are limited to 12,000 characters and 512 distinct adjacent pairs; repeated pairs are solved once, without a Cartesian font scan. Slash-escaped glyph names are supported. Joining scripts, shaping substitutions and combining-mark sequences need separate policies; combining marks break the tested adjacency. Group planning remains separate from automatic font-wide kerning or class writes.

The frozen 46-sample regression improves average author-kerning error with a measured movement penalty (default 2.0); see [full report](docs/benchmarks/corpus46-report.md). Some families still worsen, and perceptual quality remains experimental. Fixed-pitch fonts preserve advances and are excluded from optical changes. Native Glyphs 3.5 validation covers eight PT Sans/PT Serif styles, with master and static-instance paths, progress, model preview and exact restore: [native checks](docs/native-glyphs-validation.md). This does not establish perceptual quality or multi-master interpolation compatibility for every source font. [Russian testing instructions](docs/testing-ru.md).

The pair solver uses [exact staged search](docs/staged-search.md): geometry, interaction lower bounds, then local balance only for candidates that can still win. It preserves the original discrete search grid and saves no solver stages.

## Development

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -v`

`ruff check .` reports syntax errors, undefined names and unused imports. CI runs both on macOS and Linux; [setup.md](setup.md) describes the layout.

`python -m experiments.class_inventory font.ttf --base-candidates --workers 2 --output groups.json`

[Field model and references](docs/directional-field-equilibrium.md) · [Group planning](docs/representative-analysis.md) · [Whole-font roadmap](docs/kerning-workflow-and-classes.md) · [Frozen 46-sample results](docs/benchmarks/corpus46-report.md) · [Historical corpus](docs/benchmarks/ofl-corpus.md)
