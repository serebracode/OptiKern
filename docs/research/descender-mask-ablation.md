# E22: isolate the influence of ink below the baseline

Status: synthetic diagnostic, no production change. The twelve pairs and
controls were [registered before the run](height-accent-plan.md). For each
of 38 proportional OFL styles, render the actual pair at 80 px/em, then
create a second mask with only pixels below the baseline removed. Both masks
use the unchanged field solver, same HH/nn reference, 89% Strength and
integer font-unit output. This does **not** create a real font variant or an
author-approved clipped kern; it measures solver sensitivity only.

Across 456 pairs, 412 masks lost ink below the baseline, but only 53 fitted
kerns changed. Median absolute change is zero and mean absolute change is
**1.66 units per 1000 em**. The largest mean effects are `gg` (6.14), `Tg`
(2.91), `Ag` (2.91) and `Tp` (2.67). `pA` changes in one style out of 38;
`Ta`, `AA` and `oo` controls change in none. `To` changes in one style,
consistent with occasional overshoot pixels rather than a descender.

The full model's author MAE on these pairs is 18.61; the clipped diagnostic
is 18.65. This is not a valid quality comparison for the artificial glyph,
but it shows no aggregate reason to drop lower extents. **Decision:** retain
the full outlines and full collision checks. Do not introduce a separate
descender Strength or a generic below-baseline penalty from this evidence.
The accent result identifies a larger and more structured issue above the
body, which should be tested next.

[Derived per-pair results](descender-mask-ablation.json) and
[reproduction script](../../experiments/descender_mask_ablation.py).
