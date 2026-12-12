# E26: does direction improve the E25 gate?

Status: research only, 12 December 2026. Production OptiKern, `main`, and the installed Glyphs instrument are unchanged.

## Question and method

[E25](naive-baseline-floor.md) found that a hybrid of a directional-field gate and a mean-gap value rule had lower author-table error than either rule alone. That does not isolate direction: the gate may simply reduce the number of corrections. This experiment compares three gates while holding the correction fixed: `mean_gap` at **38% Strength**, rounded to an integer in the source font's units. The gates are absolute raw directional-field correction (E25 threshold **37.5** per 1000 em), absolute isotropic-field correction, and absolute raw mean-gap correction. The isotropic field was recomputed with the *same* balance and vertical-profile terms and movement penalty **2** as the directional field. Its unpenalized predictions reproduced all **1,075** stored `isotropic_matched` values exactly before the new penalty was used.

The 46-font proportional subset contains 1,075 tested pairs in 20 families; the earlier eight-instance transfer set has 236 pairs. `HH`, `nn`, and `НН` are reference controls and excluded. In each family-held-out fold, comparator thresholds were selected **without author values** to match the directional gate's pass count on the other families. Ties in discrete field scores prevent exact matching at a fixed threshold. A second analysis therefore ranks each comparator's scores within each held-out family and retains exactly as many pairs as the directional gate; ties use a fixed hash of font and pair names, never the author value. This second control equalizes intervention count exactly, but uses the test family's unlabeled score distribution. Neither procedure is a perceptual quality test.

## Results

| Family-held-out 46, threshold learned on other families | Directional | Isotropic, movement 2 | Mean-gap gate |
|---|---:|---:|---:|
| Selected pairs | 384 | 410 | 389 |
| MAE, all 1,075 | **14.83** | 15.51 | 16.17 |
| MAE, 411 author-nonzero | 25.35 | 24.00 | **23.66** |
| MAE, 664 author-zero | **8.32** | 10.26 | 11.54 |

The larger isotropic pass count contributes to its higher zero-row error, so this table alone cannot establish that direction improves selection.

| Exactly matched selection count within each held-out family | Directional | Isotropic, movement 2 | Mean-gap gate |
|---|---:|---:|---:|
| Pooled MAE, 1,075 pairs | **14.83** | 14.86 | 15.83 |
| Family-balanced mean MAE | **14.84** | 15.23 | 15.91 |
| Families where directional wins / ties / loses | — | 8 / 4 / 8 | 12 / 4 / 4 |

The isotropic minus directional difference in pooled MAE is only **0.03 units per 1000 em**. A descriptive family bootstrap for that difference gives roughly **−0.45 to +0.77** at 95%; it crosses zero and is not an independent population inference. The field is more useful than a bare mean-gap magnitude threshold in this set, but the *directional component* has no convincing gain over a similarly regularized isotropic field.

The full-46 comparator thresholds are 50 for isotropic and 94 for mean gap. Transferred unchanged to the earlier eight instances, the directional / isotropic / mean-gap gates give all-pair MAE **11.41 / 11.66 / 12.51**, selecting **59 / 75 / 49** pairs. When the test-set selection count is also fixed at 59, their MAE is **11.41 / 11.73 / 12.86**. The eight were previously inspected, so this is a transfer check, not an independent blind validation. The difference between directional and isotropic remains small and is not grounds for replacing the current kernel.

The threshold-fit and exact-count comparisons answer different questions. Fitted thresholds can transfer to new fonts but cannot match counts exactly when predictions are quantized. Exact-count ranking isolates selection quality, but it does not yield one fixed deployable threshold. Both are useful because they expose the role of restraint separately from the role of direction.

## Decision

The E25 hybrid remains an experimental candidate. This ablation **does not support a claim that direction is what makes its gate useful**. The directional field and movement penalty must not be credited together as proof about orientation. The current kernel stays in production. A new blind text test should compare the fixed current core, `mean_gap` at 47%, and the E25 hybrid at gate 37.5 / value Strength 38%, with a prespecified product Strength for the core, Latin and Cyrillic text, and untouched families. The 47% setting comes from author-nonzero development rows; it is not a validated default. Keep the candidate arms fixed before generating cards. The author table can rank errors, but only visual judgments can decide whether the extra corrections help rhythm.

## Reproduce

Exact input fonts and SHA-256 hashes are in the private `OptiKern-research-fonts` repository; public [source links](font-sources.md) and manifests identify them. The generator verifies each binary hash. Run from this repository's persistent checkout:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.isotropic_gate_predictions \
  --font-dir ../OptiKern-research-fonts/corpus46 \
  --baseline docs/research/naive-baseline46.json \
  --manifest docs/benchmarks/corpus46-manifest.json \
  --output docs/research/isotropic-movement2-46.json --workers 6
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.isotropic_gate_predictions \
  --font-dir ../OptiKern-research-fonts/holdout8 \
  --baseline docs/research/naive-baseline8.json \
  --manifest docs/research/holdout8-manifest.json \
  --output docs/research/isotropic-movement2-8.json --workers 6
.venv/bin/python -m experiments.gate_direction_ablation
```

The complete pair predictions and fold results are in [the JSON report](gate-direction-ablation.json). Author zeros include absent pair records and class-default cells, so they are not definitive judgments that a pair should never be kerned.
