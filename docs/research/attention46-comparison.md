# Matched comparison of the three attention variants on open-source fonts

This compares E12 (soft equidistance), E13 (equidistance multiplied by opposing
distance gradients) and E14 (opposing gradients alone) against the original
field model. It reuses their full 46-font runs; it does not rerun inference.
The comparison script verifies identical `(font, pair)` inventories, author
values and baseline predictions before scoring. The frozen manifest pins the
font binaries. There are 1399 matched observations. The main score has 1075
proportional non-control observations from 20 families: 456 ASCII Latin pair
observations, 510 containing Cyrillic, and 109 other pairs. Monospaced samples
remain diagnostics rather than optical-kerning targets.

| Strength | Baseline | E12 | E13 | E14 |
|---|---:|---:|---:|---:|
| 35% | 17.93 | 18.53 | 18.28 | 17.87 |
| 89% | 20.22 | 18.81 | 20.51 | 21.70 |
| 100% | 22.21 | 20.04 | 22.27 | 24.06 |

All numbers are pooled mean absolute error against the saved author kerning,
normalized to 1000 UPM after integer output. A lower number is useful evidence,
not an independent perceptual quality measurement.

At 89% E12 improves 17 of 20 families, and at 100% it improves 18 of 20.
Its family-balanced MAE goes from 21.46 to 18.24 (89%) and 24.24 to 20.05
(100%). At 35%, E12 improves only 5 families and its family-balanced error
increases from 16.08 to 16.38. The largest family regression at 89% is PT
Sans (+2.51 units). E13 improves 8 families at 89%, E14 only 1. The weak pooled
35% gain of E14 does not survive family balancing (16.08 to 16.37).

E12 also improves the author-table comparison within ASCII Latin and Cyrillic
at high strength: at 89%, 24.50 to 22.32 for ASCII Latin and 18.02 to 17.62
for Cyrillic. These labels classify the selected pair text, not the whole
font's script coverage or shaping behavior. They do not establish universal
Cyrillic quality; the corpus was already used to develop the model.

**Decision:** E12 is the only one of these three worth further investigation.
It remains outside the production tool because it worsens Charot AV/VA and
regresses at 35%. E13 and E14 remain rejected. The next comparison needs
previously unseen families and designer review of words and paragraphs,
including both scripts. No threshold or post-hoc per-letter switch is added.

[Machine-readable matched comparison](attention46-comparison.json) contains
per-family, per-font and per-script values, counts and worst regressions.
