# E12: equidistant attention, research branch

One operator inspired by [ElectricBubble's attention mask](https://skosch.github.io/electricbubble/)
was implemented independently, not copied from its code. At each white pixel,
the original pair-field interaction is multiplied by

`exp(-4 * ((d_left-d_right)/(d_left+d_right))**2)`

where `d` is Euclidean distance to each glyph. Sharpness 4 was fixed before
the runs. All baseline fields, weights, HH/nn reference, movement penalty,
search domain and collision guards were retained. This is **one attention
factor**, not a reproduction or performance claim for complete ElectricBubble.

## Matched author-kerning comparison

Integer output MAE, font units (46 frozen open-source samples; 1075
proportional non-control observations):

| Strength | Baseline | E12 | Families better / worse (20) |
|---|---:|---:|---:|
| 35% | 17.93 | 18.53 | 5 / 15 |
| 89% | 20.22 | 18.81 | 17 / 3 |
| 100% | 22.21 | 20.04 | 18 / 2 |

On Founder, Startup and Taler, nine source masters and 369 matched pairs,
the zero-reference arm gave:

| Strength | Baseline | E12 |
|---|---:|---:|
| 35% | 30.20 | 32.24 |
| 89% | 28.28 | 26.24 |
| 100% | 32.11 | 28.83 |

Family/master regressions remain, including Founder Heavy and Startup Black
at full strength. On Charot's native Glyphs-derived binary silhouettes at
89%, baseline predicts AV/VA/AT/TA = -78/-67/-134/-156 and E12 predicts
-67/-56/-122/-145. The designer's recorded preference is
-100/-80/-110/-120. Thus E12 moves the T pairs in the preferred direction
but worsens the V pairs. The specific AVA/ATA problem remains unresolved.

**Decision:** retain E12 as a research candidate only. It is not a universal
improvement and does not pass the visual diagnostic or independent validation
gate. No production kernel, Glyphs installation or source font was changed.
The 46-font set and three authored families have already influenced model
development; they cannot be called independent blind tests. The Charot
calculation used native captured outlines but an external numerical worker,
not a new in-app live preview. Authors' kerning is an empirical proxy.

[46-font raw predictions](equidistant-attention46.json) and
[authored-master predictions](authored-equidistant.json) retain per-pair results.
Private raster captures and authored outlines remain outside the repository.
