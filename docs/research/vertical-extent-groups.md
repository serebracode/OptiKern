# D07: font-relative height groups in the legacy pair inventory

Status: descriptive audit, **not** a proposed height-specific kern rule.
Using the hash-pinned proportional subset of the 46 OFL fonts, the existing
89% integer predictions are compared with compiled author kerning. Glyphs
is not changed. Each pair is rendered at 80 px/em with the same binary
renderer as the earlier 46-font benchmark. Each font's H and n ink heights
set the high/low midpoint. Above-cap and below-baseline reach are measured
from visible pixels; the category names do not assert that a contour is a
diacritic or a descender.

| Geometry group | Observations | Recorded nonzero | All-pair MAE | Nonzero MAE | Nonzero signed model−author |
|---|---:|---:|---:|---:|---:|
| Above H cap | 79 | 3 | 7.52 | 13.50 | −0.83 |
| Below baseline | 310 | 136 | 20.79 | 28.04 | +19.47 |
| Both high | 497 | 182 | 20.13 | 29.84 | +6.02 |
| Both low | 76 | 6 | 1.42 | 12.50 | −12.00 |
| Mixed height | 147 | 84 | 31.40 | 31.51 | +11.66 |

MAE values are font units per 1000 em. The large mixed-height error is **not
evidence that mixed height itself causes the error**: that bin contains
almost entirely `To`, `Ta`, `Vı` and a symbol pair. Both-low contains almost
only `oo` and `ıı`. Above-cap is dominated by Cyrillic accented pairs and
punctuation; only three observations have recorded nonzero author kerning.
Below-baseline is dominated by several distinct Cyrillic shapes, so its
positive signed error also cannot be assigned to descender depth. A compiled
zero may mean no kern record rather than a deliberate zero.

**Decision:** do not create high/low, accent or descender classes from these
pooled means. The predeclared [E21 matched accented-pair study](height-accent-plan.md)
changes only one glyph in a pair and tests whether the model follows or breaks
author inheritance. Below-baseline effects require a matched geometric
ablation before model changes.

[Derived per-pair numbers](vertical-extent-groups.json) and
[reproduction script](../../experiments/vertical_extent_groups.py). The
private font binaries are outside Git.
