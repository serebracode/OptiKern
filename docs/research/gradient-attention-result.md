# E13–E14: gradient-direction attention

Both hypotheses were specified before evaluation in
[E13 plan](opposing-gradient-plan.md) and [E14 plan](gradient-only-plan.md).
The operator follows one qualitative cue in
[ElectricBubble](https://skosch.github.io/electricbubble/): exterior distance
gradients should face each other. These are independently implemented
ablations, not the complete published framework.

On 46 frozen fonts (1075 proportional non-control observations), integer
output author-kerning MAE in normalized font units:

| Strength | Baseline | E12 equidistance | E13 equidistance × opposition | E14 opposition only |
|---|---:|---:|---:|---:|
| 35% | 17.93 | 18.53 | 18.28 | 17.87 |
| 89% | 20.22 | 18.81 | 20.51 | 21.70 |
| 100% | 22.21 | 20.04 | 22.27 | 24.06 |

On Founder, Startup, Taler (nine masters, 369 matched pairs, zero HH/nn arm):

| Strength | Baseline | E12 | E13 | E14 |
|---|---:|---:|---:|---:|
| 35% | 30.20 | 32.24 | 31.37 | 29.99 |
| 89% | 28.28 | 26.24 | 27.57 | 29.40 |
| 100% | 32.11 | 28.83 | 30.85 | 34.09 |

On native-captured Charot silhouettes at 89%, baseline AV/VA/AT/TA is
-78/-67/-134/-156; E12 is -67/-56/-122/-145; E13 is
-78/-56/-134/-156; E14 is -78/-67/-145/-167. The designer's recorded
preference is -100/-80/-110/-120. Neither gradient formulation helps the
specific mismatch; E14 worsens AT/TA.

**Decision:** reject E13 and E14 for integration. E12 remains a limited
high-strength research candidate, not an accepted model. The same fonts were
used to decide which cue to inspect next, so these are development comparisons,
not independent validation. No Glyphs source font or product kernel changed.

Raw per-pair results: [E13 frozen](opposing-gradient46.json),
[E13 authored](authored-opposing.json), [E14 frozen](gradient-only46.json),
[E14 authored](authored-gradient-only.json).
