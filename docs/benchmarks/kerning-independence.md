# Kerning independence and author comparison

Run: 2026-12-07. Frozen 46-font corpus; 27 family keys. No parameter tuning in this audit.

## Paired removal test

All 46 samples and 1399 supported pair observations produced exactly identical worker reports before and after removing kerning. Input masks, reference bands and unkerned shaping also matched exactly. No remaining kern-on/kern-off shaping differences in the cleared copies.

Cross-check against `corpus46-results.json`: no changed raw model predictions or author values across these observations, using a 0.011-unit tolerance per 1000 UPM to accommodate the historical report's two-decimal rounding.

Positive control: 414 pair observations in 36 samples had an actual shaping effect from author kerning before removal. Samples with no active kerning on this inventory are weaker controls.

Only temporary copies were edited. Legacy kern tables were removed; GPOS kern/vkrn feature lookup lists were emptied, preserving unrelated GPOS. Frozen source hashes were verified. A synthetic-font test additionally verifies unchanged glyph/metric tables and preservation of unrelated dist positioning.

## Comparison with author values

All distances below are font units normalized to 1000 UPM. Controls HH, nn and НН are excluded from quality metrics. Proportional aggregate: 1,075 observations; mean absolute deviation from author kerning is **17.94** for OptiKern and **20.61** for zero kerning. These are agreement scores, not perceptual ratings.

Diagnostic totals across all samples: 0 pair errors, 1 search-boundary optima, 7 scaled raster checks failing. Aggregate MAE includes numerical predictions flagged for review; the native output policy excludes ineligible pairs.

Proportional samples worse than the zero-kerning comparison: Andika, Charis SIL, GFS Neohellenic, Libertinus Sans, PT Sans Narrow Bold, PT Serif Caption Italic, PT Serif Italic.

| Sample | Mode | Weight | Italic | Pairs | Active author kern | Model MAE | Zero MAE |
|---|---|---:|:---:|---:|---:|---:|---:|
| Amiri (Latin subset) | latin subset | 400 | no | 16 | 3 | 17.01 | 7.21 |
| Andika | proportional | 400 | no | 32 | 0 | 15.09 | 0.00 |
| Bitter | proportional | 400 | no | 32 | 19 | 24.36 | 28.17 |
| Cascadia Code | mono | 400 | no | 34 | 0 | 12.28 | 0.00 |
| Charis SIL | proportional | 400 | no | 32 | 0 | 11.31 | 0.00 |
| Computer Modern Unicode | proportional | 500 | no | 34 | 9 | 14.93 | 23.26 |
| Cooper Hewitt | proportional | 705 | no | 16 | 5 | 19.09 | 27.21 |
| Fira Mono | mono | 400 | no | 34 | 0 | 23.14 | 0.00 |
| Fira Sans | proportional | 400 | no | 34 | 12 | 11.17 | 15.55 |
| GFS Neohellenic | proportional | 400 | no | 18 | 0 | 20.51 | 0.00 |
| Gentium Plus | proportional | 400 | no | 34 | 6 | 9.74 | 12.14 |
| IBM Plex Sans | proportional | 400 | no | 34 | 14 | 9.88 | 20.32 |
| Inconsolata | mono | 400 | no | 16 | 0 | 23.75 | 0.00 |
| Inria Sans | proportional | 400 | no | 16 | 6 | 18.12 | 22.50 |
| Inria Serif | proportional | 400 | no | 16 | 6 | 14.12 | 20.93 |
| Inter Regular | proportional | 400 | no | 34 | 9 | 11.70 | 22.29 |
| JetBrains Mono | mono | 400 | no | 34 | 0 | 19.62 | 0.00 |
| Lato | proportional | 400 | no | 34 | 14 | 17.66 | 27.69 |
| Libertinus Sans | proportional | 400 | no | 34 | 7 | 16.55 | 14.29 |
| Libertinus Serif | proportional | 400 | no | 34 | 8 | 13.36 | 15.90 |
| Merriweather | proportional | 400 | no | 33 | 25 | 20.74 | 26.13 |
| Noto Sans | proportional | 400 | no | 34 | 10 | 13.00 | 17.42 |
| Noto Serif Regular | proportional | 400 | no | 34 | 8 | 11.65 | 16.45 |
| PT Mono | mono | 400 | no | 32 | 0 | 14.48 | 0.00 |
| PT Mono Bold | mono | 700 | no | 32 | 0 | 7.09 | 0.00 |
| PT Sans | proportional | 400 | no | 32 | 12 | 22.11 | 26.48 |
| PT Sans Bold | proportional | 700 | no | 32 | 13 | 27.19 | 30.66 |
| PT Sans Bold Italic | proportional | 700 | yes | 32 | 13 | 26.50 | 27.86 |
| PT Sans Caption | proportional | 400 | no | 32 | 11 | 19.59 | 25.62 |
| PT Sans Caption Bold | proportional | 700 | no | 32 | 13 | 29.77 | 33.69 |
| PT Sans Italic | proportional | 400 | yes | 32 | 13 | 22.29 | 24.55 |
| PT Sans Narrow | proportional | 400 | no | 32 | 12 | 19.40 | 21.97 |
| PT Sans Narrow Bold | proportional | 700 | no | 32 | 13 | 26.05 | 25.90 |
| PT Serif | proportional | 400 | no | 32 | 11 | 17.41 | 19.14 |
| PT Serif Bold | proportional | 700 | no | 32 | 11 | 21.30 | 22.07 |
| PT Serif Bold Italic | proportional | 700 | yes | 32 | 14 | 21.28 | 23.21 |
| PT Serif Caption | proportional | 400 | no | 32 | 11 | 21.37 | 21.59 |
| PT Serif Caption Italic | proportional | 400 | yes | 32 | 14 | 22.18 | 21.62 |
| PT Serif Italic | proportional | 400 | yes | 32 | 14 | 19.42 | 19.31 |
| Padauk (Latin subset) | latin subset | 400 | no | 16 | 0 | 15.00 | 0.00 |
| STIX Two Text | proportional | 400 | no | 34 | 10 | 18.55 | 23.06 |
| Source Sans Pro | proportional | 400 | no | 34 | 13 | 11.27 | 17.90 |
| Source Sans Pro Bold | proportional | 700 | no | 34 | 12 | 15.22 | 19.03 |
| Source Sans Pro Italic | proportional | 400 | yes | 34 | 17 | 18.88 | 23.52 |
| Source Serif Pro | proportional | 400 | no | 34 | 15 | 19.60 | 26.45 |
| Spectral Regular | proportional | 400 | no | 32 | 11 | 12.87 | 15.34 |

## Scope and reproducibility

The audit uses the production Glyphs numerical worker with Pillow BASIC silhouettes and HarfBuzz unkerned advances. It does not import all fonts into Glyphs or establish native outline-renderer equivalence. Regular, bold, italic and bold italic styles are present in PT Sans and PT Serif; Source Sans Pro has regular, bold and italic. All corpus entries are the frozen binaries, including static instances of variable sources.

Strength 35%, movement weight 2.0 and raster size 80 are fixed before the paired test. Those settings were previously selected using author kerning: removing input kerning does not undo that statistical dependence. No new settings were selected here. The curated pair inventory does not cover every pair or glyph. Mono samples are diagnostics; the production tool preserves fixed-pitch fonts.

```sh
python -m experiments.kerning_independence \
  --font-dir /path/to/optikern-corpus46 --workers 4 \
  --output docs/benchmarks/kerning-independence-results.json
```

Final pair-level results: [JSON](kerning-independence-results.json). No solver stages or resume checkpoints are saved. Temporary cleared fonts are deleted when each sample finishes.
