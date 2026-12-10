# E10: shape-conditioned field target

This experiment follows the [preregistered design](shape-calibration-plan.md).
The pair target energy is the author's HH/nn reference energy multiplied by
`exp(theta_mass * log(M/Mref) + theta_open * (D-Dref)/body_height)`.
M sums both glyphs' native antialiased ink coverage. D averages recession of
the two facing outlines from their own extrema. Neither descriptor uses glyph
names, kerning groups or pair identities. The old interaction field, profile
and clearance terms remain. Movement penalty is zero in both comparison arms.

Founder, Startup and Taler supply nine actual masters and 63 native captured
pair/master cases. Only 49 explicit author records enter coefficient fitting;
14 implicit-zero observations are retained but are not scored as confirmed
expert decisions. No authored placement was excluded as unsafe at this stage.
The outer split holds out an entire family and all its masters. Inner
family-held-out log-energy error selects ridge alpha from .01, .1, 1, 10.
The same integer-unit local refinement is used in both inference arms.

| Strength | Zero-coefficient baseline MAE | Learned shape target MAE |
|---|---:|---:|
| 35% | 41.67 | 50.14 |
| 89% | 35.76 | 38.29 |
| 100% | 41.06 | 40.22 |

The family held-out MAE is worse for Founder at every strength. Startup and
Taler improve only at full strength, while both regress at 35% and 89%.
The outer-fold coefficients and each prediction are recorded
in [the derived report](shape-target-lofo.json). This is a limited native
capture inventory; it does not cover all scripts, classes or variable-font
instances. These three families had already influenced the hypothesis, so
the outer split tests transfer *within development data*, not true independent
generalization.

**Decision:** reject this two-feature calibration for production. The result
does not support adding its coefficients or descriptors to the Glyphs tool.
It also does not refute every possible font-conditioned rhythm model; the
features, sparse training pairs and zero-movement objective were specific
choices. No user source or installed app was changed.
