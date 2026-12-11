# Horizontal projection sign diagnostic

Status: targeted diagnostic, 11 December 2026. **Sign-aware projection is mathematically distinct, but does not explain the pilot's errors on the inspected pairs.** No production change.

The [first-visible-contact solver](../../experiments/visible_contact_force.py) originally multiplied each local scalar force by `abs(ray_x)`. This is correct for a left-glyph ray traveling right or a right-glyph ray traveling left. For a reverse ray, the horizontal force on the **right** glyph instead uses `ray_x` for a left emitter and `-ray_x` for a right emitter. The diagnostic adds this signed projection as a separate variant. Visibility, five rays, normal-centered weights, `ρ=2`, `λ=8`, font-specific `d₀`, overlap gate, active-contour requirement and integer shift grid are identical. A reverse ray is one whose signed projection is negative.

Focused [tests](../../tests/test_visible_contact_force.py) establish the mechanism. Parallel strokes have zero reverse rays and identical absolute/signed forces. A synthetic left overhang above a right stem has 60 reverse rays among 315 visible rays at the inspected placement. Their net contribution changes from **−0.0423** to **+0.0423** force units under signed projection; total pair force changes from **−0.3900** to **−0.3054**. Thus `abs` can misstate the force, and the test exercises a real geometric distinction.

The three already inspected fonts were rerun without fitting. At the absolute variant's chosen shift (for undefined Spectral `To`, the legal point with minimum force magnitude):

| Font | Pair | Reverse / visible rays | Reverse share of absolute force | Absolute shift | Signed shift |
|---|---|---:|---:|---:|---:|
| PT Sans | HH, AV, AT, To | 0 in each | 0% | −1, −9, −9, −10 px | Same |
| Spectral Regular | HH, AV, AT, To | 0 in each | 0% | +9, −10, −2, undefined | Same |
| Inter Regular | HH, AV, AT | 0 in each | 0% | −1, −12, −14 px | Same |
| Inter Regular | To | 2 / 193 | 0.05% | −15 px | −15 px |

For Inter `To`, the total force at −15 px changes from **0.02899** to **0.02934**; this is far too small to alter its chosen integer shift. The [full curves and per-shift reverse diagnostics](projection-sign-diagnostic.json) retain the count, signed reverse contribution and absolute-force share. The shift grid is 1 px, or 12.5 units per 1000 em at this raster size. Equal integer shifts do not prove equal continuous roots, but the measured reverse contribution near these decisions is negligible.

Conclusion: keep the sign-aware definition available in research code, but close it as an explanation of the current error on these three fonts. The earlier uniform-weight control only tested weight concentration **within an already normal-oriented ray fan**; it did not test removal of normal orientation or rotation of the fan. Do not claim from either comparison that contour orientation itself is useless. A later visual study must report any `undefined` result and the predetermined fallback separately, so a hybrid output is not mistaken for a pure force model.
