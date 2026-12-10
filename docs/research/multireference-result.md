# E15: four geometry-selected reference pairs

This experiment follows the [preregistered protocol](multireference-plan.md).
HH/HO/OH/OO and nn/no/on/oo are measured at zero kerning. Each glyph's
facing-side recession profile is compared with straight and round prototypes
over 16 normalized height samples. The nearest prototype determines the
reference pair. The measured target is then passed to the unchanged field
solver. This choice uses geometry, not the tested glyph's name. Hersch et al.
motivate reference intervals, but do not derive this formula.

The original HH/nn and new four-reference arms use identical rasterization,
search, movement weight 2, Strength scaling and author-kerning extraction.
The eight OFL instances had already been inspected for E12, so they are now
development data, not blind validation. The 46-font corpus is also development
data. On the eight instances an all-pair baseline check found identical
predictions across the two benchmark implementations before comparing E15.

| Data / strength | Baseline MAE | E15 MAE | Baseline nonzero-author MAE | E15 nonzero-author MAE |
|---|---:|---:|---:|---:|
| 8 instances, 35% | 14.90 | 14.72 | 40.07 | 39.84 |
| 8 instances, 89% | 13.75 | 13.33 | 24.99 | 24.39 |
| 8 instances, 100% | 14.92 | 14.32 | 26.14 | 25.08 |
| 46 fonts, 35% | 17.93 | 18.31 | 37.57 | 38.96 |
| 46 fonts, 89% | 20.22 | 20.30 | 29.21 | 30.46 |
| 46 fonts, 100% | 22.21 | 22.15 | 31.31 | 32.31 |

Scores normalize integer-output absolute author error to 1000 UPM. The
eight-instance score excludes HH, nn and НН, leaving 236 observations and 74
nonzero-author pairs; the 46-font proportional non-control score has 1075
observations and 411 nonzero-author pairs. The eight-instance comparison
changes 32 of 236 predictions. The 46-font comparison changes 114 of 1075.
At 89%, two of four new families improve, and 11 of 20 development families
improve. A lower family-balanced mean on the 46-font data does not compensate
for pooled and nonzero-pair regressions.

**Decision:** do not integrate this reference-selection rule. Four reference
pairs are not intrinsically wrong; the chosen side descriptor and nearest
prototype rule are too weak to establish a transferable improvement. In
particular, explicit/implicit zero distinctions and true style intent remain
unresolved. No new parameter will be fit to these now-viewed fonts. The next
candidate needs a new, separately frozen validation cohort.

[Eight-instance per-pair report](multireference8-results.json) and
[46-font per-pair report](multireference46-results.json) include selected
references, predictions, source hashes and timing. Font binaries, outlines
and user source files remain outside the repository. No production code,
installed Glyphs app or `main` branch was modified.
The [46-font experiment manifest](multireference46-manifest.json) pins the
exact pair inventory for reruns.
