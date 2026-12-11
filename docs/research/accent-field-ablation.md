# E23: remove upper additions from the field, retain full-outline safety

Status: research candidate **rejected as a universal accent rule**. The
[protocol](accent-field-plan.md) was fixed after E21 exposed the accent
problem. It therefore uses development fonts, not independent validation.

For each known base/accent pair, remove from the changed glyph only ink above
the corresponding base glyph's top in the field calculation. Fit the same
HH-referenced, movement-weight-2 solver at 80 px/em and Strength 89%, then
check the proposed shift against the **full original outlines**. If that
placement is unsafe, use the full-field result. The base/accent relation is
supplied by the experiment, not inferred; this is a mechanism test, not a
whole-font implementation.

| Proportional cohort | Comparisons | Full-field change MAE | Upper-trim change MAE | Full-field absolute author MAE | Upper-trim absolute MAE |
|---|---:|---:|---:|---:|---:|
| All comparisons | 912 | 10.10 | 6.40 | 33.38 | **34.45** |
| Both author kerns nonzero | 796 | 7.17 | 3.36 | 27.33 | 27.18 |
| Both author kerns nonzero, changed by ≥0.5 | 105 | **14.68** | 24.08 | — | — |
| Both author kerns nonzero, unchanged | 691 | 6.03 | 0.21 | — | — |

MAE values are units per 1000 em. The trim changes 372 of 912 predictions;
13 proposed shifts fail the full-outline safety check. It nearly eliminates
spurious delta for inherited uppercase accents, and also lowers the pooled
delta error for `To/Ta`. But the pool hides a decisive regression: among
105 recorded, changed accent pairs, delta error rises by about **9.4 units**.
The full-outline collision guard cannot detect a spacing that is safe yet
visually wrong. The all-pair absolute author error also rises.

**Decision:** do not integrate a blanket upper-mark exclusion. Geometry must
decide how much the upper component contributes to perceived interaction,
and the decision needs a reliable *within-shape* signal. The eight additional
OFL styles remain reserved **for these accent pairs**; their accented author
values were not inspected to tune E23. These families were seen in earlier,
different studies and are not wholly new fonts.

[Derived per-pair results](accent-field-ablation.json) and
[reproduction script](../../experiments/accent_field_ablation.py).
