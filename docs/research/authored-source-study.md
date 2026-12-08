# Authored source study: Founder, Startup, Taler

2026-12-08. Three user-provided families; nine actual masters, 26 declared
instances. Instances are inventory only: no interpolation has been evaluated.
The original source files were read only; hashes were checked before/after each
audit and experiment. Complete outlines, source paths and generated fonts are
not committed. The JSON files contain derived measurements and pair records.

## Authored pair evidence

All values below are font units; all three sources use UPM 1000. These are
resolved effective source records, including groups and glyph exceptions,
not values inferred from names. Thin/Regular/Heavy etc. are master names.
Taler's final master is called Bold in this file, though the endpoint instance
is named Black. Founder's Regular instance does not coincide with its Regular
master. Do not silently substitute instance names for master data.

| Family / master | AV | VA | AT | TA | HH | HO | OH | OO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Founder / Thin | -80 | -80 | -100 | -100 | 10 | 0 | 0 | 0 |
| Founder / Regular | -85 | -85 | -90 | -75 | 10 | -5 | -5 | -5 |
| Founder / Heavy | -100 | -100 | -80 | -80 | 5 | 10 | 10 | 20 |
| Startup / Thin | -120 | -120 | -110 | -95 | 0 | 0 | 0 | 0 |
| Startup / Medium | -100 | -100 | -95 | -90 | 0 | 0 | 0 | 0 |
| Startup / Black | -90 | -90 | -90 | -80 | 0 | -5 | 0 | 0 |
| Taler / Thin | -120 | -120 | -85 | -80 | 10 | -5 | -5 | 15 |
| Taler / Medium | -140 | -140 | -85 | -70 | 8 | -7 | -7 | 15 |
| Taler / Bold | -150 | -145 | -100 | -75 | 20 | -10 | -10 | 20 |

Main implications:

- Founder changes from AV/VA=-80 versus AT/TA=-100 in Thin to -100 versus -80
  in Heavy. Startup and Taler provide other proportions and asymmetries.
  There is no universal glyph-name ratio between diagonal and overhang pairs.
- HH is nonzero in Founder and Taler. OO can be positive even when HO is
  negative. One zero-HH target cannot encode these different style decisions.
- Kerning numbers alone omit existing spacing: e.g. Founder H sidebearings
  decrease from 100/100 in Thin to 35/35 in Heavy. Pair gaps must be studied
  together with outlines and advances.
- An implicit zero record is reported as missing kerning, not automatically
  an explicitly approved expert anchor. Explicit zero exceptions remain distinct.

## Coverage and source reader

43 selected pairs per master = 387 resolved observations, 207 glyph/master
measurements. The sources contain 16,021 LTR kerning records in total. Selected
curve bounds include cubic extrema and explicit component transforms; all
207 selected measurements succeeded. No crossing-exception conflicts were
found in the selected pairs. Native component auto-alignment and shaping are
not executed by the offline reader, so this is not a native export proof.

- [Founder audit](founder-source-audit.json)
- [Startup audit](startup-source-audit.json)
- [Taler audit](taler-source-audit.json)

## E04: reference conditioning

Generate temporary, unhinted decomposed CFF fonts without any kern/GPOS tables.
Both arms render identical zero-kerning silhouettes. The baseline uses HH/nn
at zero. The conditioned arm uses only the saved HH/nn values to construct its
reference metrics. All other author values are read only after inference for
scoring. HH and nn are excluded from the scored rows. No parameters are tuned.
This is an anchor-conditioned experiment, not fully blind from-zero inference.
Other references (HO/OH/OO and no/on/oo) are not used in this experiment.

41 pairs x 9 masters = 369 scored observations at raster size 80. Integer-output
MAE versus authored kerning:

| Reference arm | 35% | 89% | 100% |
|---|---:|---:|---:|
| Zero HH/nn | 30.20 | 28.28 | 32.11 |
| Authored HH/nn | 30.76 | 28.43 | 32.28 |

Changing one reference alone does not solve the model. This does not reject
multi-reference calibration: that is a different, untested model. Small anchor
values also quantize on the coarse reference raster.
[Full per-master and per-pair results](authored-reference-ablation.json).

## E05: numerical-resolution audit

Compare the same 90 selected pair/master observations at sizes 80 and 160.
Raw full-strength optima differ in 35/90 cases, mean absolute change 6.39 units,
maximum 87.5 units. On this matched subset, author MAE changes:

| Raster | 35% | 89% | 100% |
|---|---:|---:|---:|
| 80 | 25.60 | 22.22 | 24.84 |
| 160 | 24.91 | 20.03 | 23.16 |

The pixel shift grid is 12.5 font units at size 80, 6.25 at 160, 3.125 at 320.
Rounding the eventual output to integers does not increase inference precision.
A small follow-up checks no/OH in the three Thin masters at size 320 (6 rows):

| Example, raw correction | 80 | 160 | 320 |
|---|---:|---:|---:|
| Founder Thin no | +87.5 | 0 | 0 |
| Startup Thin OH | +50 | 0 | -6.25 |
| Taler Thin no | +12.5 | +6.25 | 0 |

This is evidence of discretization sensitivity, not proof that 160 or 320 is
ground truth. It includes raster phase/thresholding, contour sampling and grid
changes. Only 90 cases were doubled and only 6 tripled/quadrupled relative to
80; do not claim a complete high-resolution 46-font run. Increasing resolution
globally would increase cost; adaptive precision requires a separate validated
criterion. Richardson extrapolation is not justified by these samples.
[160 px](authored-precision160.json) / [320 px](authored-precision320-thin.json).

## E06: visible-domain field integration

The full outlines generate exactly the original fields and remain in safety
checks. Interaction density is integrated only in row-wise exterior corridors
between facing ink envelopes. Field construction, all coefficients and search
grid are unchanged. No IQR/coverage gate or glyph-name rules are added.
This isolates the integration domain; it is not the complete Hersch method.
It retains whole-shape contributions to the generated fields, but restricts
where the pair interaction is observed. Rows without both silhouettes or with
interleaved envelopes provide no interaction corridor. This is a material
limitation for punctuation, flourishes and nesting, not an automatic policy
assertion that such cases never kern.

| Dataset / kernel | 35% | 89% | 100% |
|---|---:|---:|---:|
| Authored 369 / original | 30.20 | 28.28 | 32.11 |
| Authored 369 / visible | 27.37 | 35.40 | 42.30 |
| Frozen proportional 1075 / original | 17.93 | 20.22 | 22.21 |
| Frozen proportional 1075 / visible | 17.44 | 26.19 | 30.27 |

The frozen run covers all 46 samples / 1399 supported observations; 1075 is
the proportional non-control scoring subset. These metrics use rounded
integer outputs in each font's UPM, then normalize errors to 1000 em units;
they differ slightly from older unquantized tables.
Boundary optima are included diagnostically in MAE; production holds them
for review. Better average error only at 35% does not justify deployment:
the higher-Strength comparisons regress substantially. E06 is rejected as a
new default. Its staged/exhaustive equality and reflection are tested on
synthetic cases; the full frozen run audits progress but is not an exhaustive
comparison at every row.
[Authored results](authored-visible-field-ablation.json) / [46-font results](visible-field46.json).

## Decisions and next mathematical requirements

Keep the installed production model unchanged. These families now belong to
development diagnostics; they cannot retrospectively be called independent
held-out families. A later blind evaluation needs newly reserved families.
No new universal formula or threshold has passed validation here.
Before tuning another visual-balance loss, separate numeric precision from
perceptual assumptions, model font-wide reference relationships rather than
only one HH/nn scalar, and retain left-right asymmetry. Explicitly compare
full-strength and user-chosen density as well as the old 35% metric. Use author
kerning as expert evidence, not a population-wide perceptual law. The manual
Charot changes remain a separate diagnostic and were not inserted as rules.

## Reproduce

```sh
.venv/bin/python -m experiments.audit_glyphs_source /path/to/Founder_UPD.glyphs --output founder-source-audit.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.authored_font_benchmark /path/to/Founder_UPD.glyphs /path/to/Startup_10-06-22.glyphs /path/to/Taler_3.31.glyphs --temporary-font-dir /private/tmp/optikern-authored-study --output authored-reference-ablation.json --workers 3
# Add --kernel visible for E06.
# Add --size 160 --pairs AV VA AT TA HO OH OO no on oo for E05.
# Add --size 320 --master Thin --pairs no OH --workers 1 for the follow-up.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.visible_field_benchmark --font-dir /path/to/corpus46 --output visible-field46.json --workers 3
```

Glyphs 2 and 3 files are parsed read-only through macOS plutil XML conversion;
JSON conversion alone cannot represent every property-list value in Taler.
Offline unhinted CFF/Pillow/Harfbuzz rendering differs from native Glyphs,
including source auto-alignment/hinting. Do not equate its pixel results with
a native edit-view measurement. Source hashes are stored in every report.
