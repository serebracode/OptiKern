# Frozen 46-sample regression and improvement — 2026-12-06

All **46 historical sample labels** were reconstructed and measured. The manifest records 46 distinct binaries, sources, versions, hashes, italic flags, weight classes and static variable-font coordinates. These are the same families/styles, not a claim of exact historical binaries: the older environment did not retain all files. Source Sans Pro 3.006 and Source Serif Pro 2.007 were recovered from their historical Adobe tags. Two wrong italic downloads were caught by the identity audit, corrected, and their model/group runs replaced before this report. No failed font is hidden as a zero result.

The complete experiment contains **1,399 supported pair observations**, or **1,268 after removing HH/nn/НН controls**. Missing cmap pairs are listed per font in the raw results. Amiri/Padauk are Latin/symbol subsets only; this does not validate Arabic or Myanmar shaping. The inventory is the same curated 34-pair protocol, not every possible pair in every font. Each of the 46 also completed a full visible-glyph side-group inventory.

## Model improvement

Add a nonnegative movement penalty to the experimental field objective: `movement_weight * abs(pixel_shift) / reference_band_height`. This keeps the Arnheim-inspired field interaction and local directional balance, while penalizing unnecessary large displacement. It does not read author kerning during inference. Seven weights (0, .25, .5, 1, 2, 4, 8) were evaluated at the existing 35% strength; the field candidates were shared, not recomputed for each weight.

Related styles and superfamily members are kept together in 20 held-out design groups (including PT Sans/Caption/Narrow, PT Serif/Caption, Noto Sans/Serif, Source Sans/Serif, Inria and Libertinus). Each fold tunes the weight on the other groups. **All 20 folds chose 2.0**. Family-averaged held-out MAE changes from **19.43 to 16.09**. This evaluates fold-specific parameter selection; the final default is trained on the full corpus. The repeated pair inventory is not unseen-pair validation.

MAE in units per 1000 em; lower is closer to author kerning:

| Subset | Pairs | Zero | Isotropic 35% | Previous directional 35% | Regularized 35% |
|---|---:|---:|---:|---:|---:|
| Proportional | 1075 | 20.61 | 19.03 | 20.01 | 17.94 |
| Proportional Cyrillic | 510 | 14.20 | 15.25 | 15.64 | 13.54 |
| Mono (raw model; excluded from tuning) | 165 | 0.00 | 29.06 | 29.56 | 16.15 |
| Amiri/Padauk Latin subsets (excluded from tuning) | 28 | 3.61 | 27.10 | 25.85 | 16.00 |

The Glyphs test build now uses weight 2.0 and records it in the job/report. The research Config default remains zero so previous experiments remain reproducible. Explicit `movement_weight=0` in a worker job recovers the old objective. Fixed-pitch fonts are blocked from optical changes based on declared fixed-pitch intent or equal positive advances across the whole eligible inventory (zero-advance marks excluded). This policy is independent of fitting.

This is an average improvement, not a universal perceptual law. Native author kerning is a comparison target, not perceptual ground truth. Pooled MAE hides per-sample regressions, so `experiments.evaluate_corpus` also emits them (`proportional_regressions` in corpus46-evaluation.json):

- Worse than the previous directional prediction at 35% (7 samples): Lato, Merriweather, PT Sans Bold, PT Sans Bold Italic, PT Sans Caption Bold, PT Sans Narrow, PT Sans Narrow Bold.
- Worse than no kerning at all, of 38 proportional samples (7): Andika, Charis SIL, GFS Neohellenic, Libertinus Sans, PT Sans Narrow Bold, PT Serif Caption Italic, PT Serif Italic. The unregularized directional model is worse than zero on 10.
- Worse than the isotropic kernel at 35%, of the same 38 (13): Lato, Merriweather, PT Sans Bold, PT Sans Bold Italic, PT Sans Caption Bold, PT Sans Italic, PT Sans Narrow, PT Sans Narrow Bold, PT Serif Bold Italic, PT Serif Caption, PT Serif Caption Italic, PT Serif Italic, Source Sans Pro Bold.

Without the movement penalty, the isotropic kernel has the lower pooled MAE in both proportional subsets (19.03 versus 20.01; Cyrillic 15.25 versus 15.64). The weight was tuned only for the directional model, so an isotropic model with the same penalty is untested. The weight was also selected at a fixed 35% strength; strength and weight both shrink predictions toward zero, and they were not tuned jointly. The model still needs native Glyphs pair/word review. The matched balance/profile ablation is retained in the raw results.

## Exact field cache

Canonical full silhouettes reuse numerical fields across translations/canvas sizes; all internal ink and detached details remain in the cache key. Approximate side classes never authorize this reuse. Buffers are bounded to 64 MiB per process, with explicit eviction and configuration invalidation. Masks at the gradient boundary use the original path.

Every one of the **46 samples was rerun with the cache**. No raw or regularized predicted shift, search-boundary flag, native measurement or rounded energy ratio changed across **1,399 observations**. See corpus46-cache-validation.json. A small 10-pair sequential comparison took 9.78 s uncached and 7.62 s cached under concurrent load; this is an indicative timing, not a controlled universal speedup.

## Candidate groups

The 46 group inventories reduce logical pair counts by **52.6–80.8%**. **16 samples still exceed one million candidate pairs**. These are approximate geometry candidates, not verified kerning classes or actual expensive evaluation counts; the current tool still applies only measured pair results. Amiri full-glyph inventory includes joining forms, but their presence here does not make them eligible for unshaped kerning. Do not enforce an arbitrary class cap that erases distinct forms.

| Sample | Pairs | Old MAE | New MAE | Left / right candidates | Candidate pairs |
|---|---:|---:|---:|---:|---:|
| Amiri (Latin subset) | 14 | 22.32 | 17.01 | 4161 / 4196 | 17,459,556 |
| Andika | 29 | 26.55 | 15.09 | 2211 / 2278 | 5,036,658 |
| Bitter | 29 | 24.66 | 24.36 | 697 / 703 | 489,991 |
| Cascadia Code | 31 | 28.08 | 12.28 | 2151 / 2218 | 4,770,918 |
| Charis SIL | 29 | 21.72 | 11.31 | 1976 / 2051 | 4,052,776 |
| Computer Modern Unicode | 31 | 17.48 | 14.93 | 1259 / 1214 | 1,528,426 |
| Cooper Hewitt | 14 | 20.96 | 19.09 | 317 / 330 | 104,610 |
| Fira Mono | 31 | 33.73 | 23.15 | 828 / 824 | 682,272 |
| Fira Sans | 31 | 12.87 | 11.17 | 1375 / 1334 | 1,834,250 |
| GFS Neohellenic | 16 | 34.73 | 20.51 | 732 / 730 | 534,360 |
| Gentium Plus | 31 | 12.89 | 9.74 | 2493 / 2483 | 6,190,119 |
| IBM Plex Sans | 31 | 12.56 | 9.88 | 505 / 519 | 262,095 |
| Inconsolata | 14 | 39.06 | 23.75 | 526 / 535 | 281,410 |
| Inria Sans | 14 | 19.06 | 18.12 | 324 / 320 | 103,680 |
| Inria Serif | 14 | 16.30 | 14.12 | 307 / 313 | 96,091 |
| Inter Regular | 31 | 18.20 | 11.70 | 1265 / 1268 | 1,604,020 |
| JetBrains Mono | 31 | 33.87 | 19.62 | 650 / 658 | 427,700 |
| Lato | 31 | 17.44 | 17.66 | 1555 / 1488 | 2,313,840 |
| Libertinus Sans | 31 | 22.05 | 16.55 | 1304 / 1338 | 1,744,752 |
| Libertinus Serif | 31 | 15.18 | 13.36 | 1529 / 1552 | 2,373,008 |
| Merriweather | 30 | 18.27 | 20.74 | 1216 / 1218 | 1,481,088 |
| Noto Sans | 31 | 17.66 | 13.00 | 2354 / 2289 | 5,388,306 |
| Noto Serif Regular | 31 | 16.21 | 11.65 | 1896 / 1801 | 3,414,696 |
| PT Mono | 29 | 29.57 | 14.48 | 461 / 458 | 211,138 |
| PT Mono Bold | 29 | 17.50 | 7.09 | 447 / 444 | 198,468 |
| PT Sans | 29 | 23.31 | 22.11 | 357 / 353 | 126,021 |
| PT Sans Bold | 29 | 24.62 | 27.19 | 366 / 363 | 132,858 |
| PT Sans Bold Italic | 29 | 23.94 | 26.50 | 376 / 375 | 141,000 |
| PT Sans Caption | 29 | 21.70 | 19.59 | 357 / 354 | 126,378 |
| PT Sans Caption Bold | 29 | 28.25 | 29.77 | 364 / 356 | 129,584 |
| PT Sans Italic | 29 | 22.44 | 22.29 | 368 / 366 | 134,688 |
| PT Sans Narrow | 29 | 18.34 | 19.40 | 350 / 349 | 122,150 |
| PT Sans Narrow Bold | 29 | 24.54 | 26.05 | 364 / 359 | 130,676 |
| PT Serif | 29 | 19.26 | 17.41 | 361 / 367 | 132,487 |
| PT Serif Bold | 29 | 22.96 | 21.30 | 362 / 373 | 135,026 |
| PT Serif Bold Italic | 29 | 22.04 | 21.28 | 383 / 390 | 149,370 |
| PT Serif Caption | 29 | 21.37 | 21.37 | 363 / 361 | 131,043 |
| PT Serif Caption Italic | 29 | 25.62 | 22.18 | 375 / 376 | 141,000 |
| PT Serif Italic | 29 | 22.12 | 19.42 | 374 / 385 | 143,990 |
| Padauk (Latin subset) | 14 | 29.38 | 15.00 | 419 / 431 | 180,589 |
| STIX Two Text | 31 | 20.69 | 18.55 | 883 / 910 | 803,530 |
| Source Sans Pro | 31 | 13.17 | 11.27 | 1065 / 1088 | 1,158,720 |
| Source Sans Pro Bold | 31 | 15.75 | 15.22 | 1114 / 1113 | 1,239,882 |
| Source Sans Pro Italic | 31 | 19.84 | 18.88 | 940 / 930 | 874,200 |
| Source Serif Pro | 31 | 20.14 | 19.60 | 665 / 695 | 462,175 |
| Spectral Regular | 29 | 13.47 | 12.87 | 660 / 684 | 451,440 |

## Reproduce

Use the exact fixture binaries matching corpus46-manifest.json. A local ZIP of the 46 fixtures was saved with the task artifacts; font binaries are not committed to this repository. Variable fonts were instantiated at wght=400 and the recorded defaults of other axes; source default names can remain in name tables (e.g. Bitter Thin/Merriweather Light), while actual geometry and OS/2 weight are pinned to 400. Python/renderer versions and all parameters are in corpus46-protocol.json.

Thirty-nine fixtures are pinned to a download URL. Seven record a version and SHA-256 but no public location: Inter Regular (4.001;git-66647c0bb), IBM Plex Sans (3.201), Noto Serif Regular (2.007), Spectral Regular (2.001), STIX Two Text (2.13 b171, instantiated at wght=400), PT Mono and PT Mono Bold. PT Mono and PT Mono Bold come from the macOS system collection `/System/Library/Fonts/Supplemental/PTMono.ttc` (recorded as `source_sha256`; faces 1 and 0), but extracting single-face files from it with fontTools 4.60.2 did not reproduce the recorded per-face hashes. Reuse the saved fixture ZIP to reproduce the recorded numbers exactly; other copies of these seven are a new baseline.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.frozen_corpus docs/benchmarks/corpus46-manifest.json --font-dir /path/to/fixtures --output results.json --workers 4
.venv/bin/python -m experiments.evaluate_corpus docs/benchmarks/corpus46-manifest.json results.json --output evaluation.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.frozen_groups docs/benchmarks/corpus46-manifest.json --font-dir /path/to/fixtures --output groups.json --workers 3
```

The runner rejects changed hashes, duplicate binaries, wrong italic labels and wrong bold weights. Native Glyphs execution remains unverified on this host. Numerical tests and compiled-font benchmarks do not verify window callbacks, visual refresh or font-copy behavior.
