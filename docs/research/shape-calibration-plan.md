# E10 plan: shape-conditioned field target

2026-12-08. Development hypothesis, not a result or deployment decision.
The authored families and their pair values were already inspected; they are
not blind data. Native captures are antialiased 8x coverage on the fixed 80px
field grid. Charot's four manual pairs are diagnostic and excluded from fitting.

Keep the full contour-field construction. Replace the universal scalar target
by `E_target = E_reference * exp(theta_mass * log(M_pair/M_reference)
+ theta_open * (D_pair-D_reference)/body_height)`.
M is total ink coverage (whole-shape information), D is facing-side exterior
recession from each glyph's own bounding edge (translation-invariant shape
information). No letter names, kerning groups or pair identities are features.
Zero reference features keep the reference target unchanged.

Reference-conditioning uses only the source HH/nn kerning to measure the intended
reference state. This is explicit calibration evidence, not blind inference
from zero. Fit log-energy targets measured at author-preferred placements.
Fit only explicit source records; implicit zeros remain evaluation observations
with weaker provenance. No learned table of pair values is created.

This was a bounded research ablation, subsequently rejected by its measured
result. It is not the OptiKern product workflow: the designer has explicitly
ruled out mandatory hand-set pairs. Future automatic candidates must infer
from optical fields and font geometry without authored values at inference.

Use two ridge-regularized coefficients with zero as the field-model prior.
Fit scaling on the training families without centering away the zero anchor.
Outer split is by complete family, keeping all related masters together.
Select ridge strength from .01,.1,1,10 by an inner family-held-out split on the
remaining families. The primary descriptive endpoint is full-model (100%)
author MAE, not the old 35% shrinkage score. Report 35/89/100 as secondary.
The target-energy calibration is studied without the previously confounded
movement penalty; compare both zero-coefficient and learned targets under the
same no-movement objective, and keep the original model as separate context.

This interpretation combines a full-shape cue with visible-side structure and
shared font references, motivated by R02/R03. Those sources do not derive this
formula or validate its features. All corpus/user data already used for design
remain development evidence. No universal perception claim follows from a
lower author-MAE score; native visual checking and new families are still needed.
