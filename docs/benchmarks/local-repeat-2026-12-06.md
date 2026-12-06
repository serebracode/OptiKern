# Five-family local repeat — 2026-12-06

Historical results and exact hashes remain in multifont-strength.md. Current filenames, versions, SHA-256, environment and provenance are recorded in corpus-manifest.json. None of the five current binaries matches its historical SHA-256: same families, different font files. This is a new regression baseline, not a byte-for-byte reproduction. The historical corpus of 46 samples has names and summary metrics, but only the core five have exact hashes documented; old binaries are not stored here.

Pillow on this macOS host lacks RAQM. The repeat uses Pillow BASIC single-glyph masks with HarfBuzz unkerned placement and effective kern-on/off advances, ligatures disabled. Backend is explicit in the raw JSON. Raster/shaping backend differences and font versions confound comparison with old results. Model coefficients and pair inventory are unchanged. Author kerning is a reference, not proof of perceptual correctness. Unsupported pairs are skipped, not zero-filled.

MAE per 1000 em, controls HH/nn/НН excluded; strength 35%.

| Font | Pairs | Zero | Directional | Isotropic | Cyrillic directional / zero |
|---|---:|---:|---:|---:|---:|
| IBM Plex Sans Regular | 31 | 20.32 | 12.56 | 10.95 | 10.5 / 17.53 |
| Inter 18pt Regular | 31 | 22.29 | 18.2 | 14.95 | 16.62 / 12.53 |
| Spectral Regular | 29 | 15.34 | 13.47 | 15.58 | 8.21 / 8.67 |
| Noto Serif Regular | 31 | 16.45 | 16.21 | 14.76 | 13.71 / 9.33 |
| PT Sans | 29 | 26.48 | 23.31 | 22.56 | 16.28 / 21.53 |

Candidate planning (128 px/em, one-pixel tolerance, dominant-component hints enabled):

| Font | Glyphs | Left / right groups | Candidate pairs | Reduction | Seconds |
|---|---:|---:|---:|---:|---:|
| IBM Plex Sans Regular | 950 | 505 / 519 | 262,095 | 71.0% | 1.706 |
| Inter 18pt Regular | 2722 | 1265 / 1268 | 1,604,020 | 78.4% | 10.682 |
| Spectral Regular | 1396 | 660 / 684 | 451,440 | 76.8% | 2.914 |
| Noto Serif Regular | 3371 | 1896 / 1801 | 3,414,696 | 70.0% | 14.023 |
| PT Sans | 715 | 357 / 353 | 126,021 | 75.3% | 0.97 |

These are candidate counts, not verified compressed kerning. Inter and Noto Serif still exceed one million pairs. No full-font optical matrix was computed in this run, and no inferred class values were applied. The pair benchmark does not measure error introduced by class inheritance. Next class work must measure candidate-member disagreement, introduce exceptions or refine groups, and budget solver work before whole-font integration. Arbitrarily merging unique glyphs to meet a group count is not supported.

Reproduce: install requirements-research.txt, provide files matching corpus-manifest.json SHA-256, and run experiments.corpus_benchmark at --size 80 plus experiments.class_inventory at --size 128 --depth 12 --tolerance 1 --base-candidates. Set OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 before starting workers. Download URLs identify sources; hashes identify the exact files if upstream changes.
