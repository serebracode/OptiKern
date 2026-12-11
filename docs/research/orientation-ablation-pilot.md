# Fixed-angle orientation ablation

Status: numerical research diagnostic, 11 December 2026. **No production integration and no perceptual-quality claim.**

The [implementation](../../experiments/orientation_ablation.py) isolates normal-centered angular weighting in the first-visible-contact force model. Every boundary sample emits rays on the same 15° grid in font coordinates. Both arms admit the same outward rays (`normal · ray > 0`), trace the same first-hit visibility and use the same signed horizontal projection, overlap gate, radial force, 80 px/em raster, and minimum 8 px active contour. **Directed** weights decay with the angle to the outward normal (30° Gaussian); **uniform** weights are equal over all outward rays. Each arm normalizes its weights over all emitted outward rays, including blocked rays. Thus visibility is held fixed and only angular weight concentration differs.

## Density check fixed on synthetic forms

On 60 px parallel strokes with `ρ=2`, `λ=8`, `d₀=5`, the 1 px-grid interpolated roots are −12.535 px directed and −12.795 px uniform. A scan on these **synthetic strokes only**, before evaluating fonts, selected `d₀_uniform = d₀_directed + 0.25 px`; the uniform root became −12.512 px. On a directly evaluated quarter-pixel grid, parallel roots are −12.195 / −12.638 px at identical density and −12.195 / −12.234 px after alignment. These differences show why integer rounding could conceal an effect. They also show that coarse-grid interpolation is not equivalent to evaluating the force on a finer raster-translation grid.

The diagonal synthetic roots on the quarter-pixel grid are −10.855 / −11.082 px at identical density and −10.855 / −10.884 px after synthetic alignment. The constructed overhang yields no accepted sign crossing in the search interval for either arm; it remains `undefined`. [Tests](../../tests/test_orientation_ablation.py) check synthetic alignment, length stability, diagonal and undefined overhang outcomes. Full curves are saved in the [pilot JSON](orientation-ablation-pilot.json).

## Familiar fonts: development diagnostics

PT Sans, Spectral Regular and Inter Regular reuse the earlier frozen binaries. At quarter-pixel evaluation, the directed/uniform/synthetically aligned uniform mean absolute deviations from author values on eight defined AV/AT/To pairs are **55.0 / 57.7 / 55.9 units per 1000 em**. Spectral `To` remains undefined in all arms. The differences between arms are small compared with the errors of the force model itself; this cohort has already been inspected and cannot validate the choice.

## New families: fixed formula, no refitting

Three families absent from the previous 46 and eight were selected from Google Fonts and SHA-pinned in the [new-font manifest](orientation-newfonts-manifest.json): Manrope 400, Alegreya Sans Regular and Lora 400. Variable sources and the exact instantiated binaries are retained in the private research-font repository. The fixed 15° grid, 30° angular width, radii, 0.25 px synthetic offset and undefined rule were applied without changing them after reading these fonts. Numerical [force curves](orientation-newfonts-results.json) and a [current-core comparison](orientation-newfonts-current-core.json) are saved.

| Arm | Defined AV/AT/To pairs | Mean absolute author difference, units/1000 em |
|---|---:|---:|
| Directed visible-contact force | 9/9 | 57.0 |
| Uniform, same density | 9/9 | 59.3 |
| Uniform, synthetic-aligned density | 9/9 | 58.2 |
| Existing OptiKern raw directional optimum | 9/9 | 49.1 |
| Existing OptiKern, movement penalty 2 | 9/9 | 31.8 |

These are pair-number diagnostics, not blinded text preferences. The force model predicts positive `To` in Lora while the recorded author kern is −49 units; both angular arms have this failure. The directed arm's roughly 1.2-unit advantage over the aligned control is small and cannot establish optical benefit. The current kernel remains the stronger numerical comparator in this sample.

The experiment does isolate **angular concentration around the normal**. It does not isolate the usefulness of the outward normal for defining which rays are admissible, because both arms use that normal to reject inward rays. Nor does it prove that any local-force aggregation is perceptually valid. A blind specimen test must keep `undefined` pairs in the inventory, predeclare a fallback, and report fallback frequency separately. No radii or angle parameters should be tuned on these three newly inspected families before that test.
