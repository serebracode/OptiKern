# E17: objective improvement over zero

Status: diagnostic only. The product kernel, Strength control and Glyphs
sources were not changed. This follows the failed raw-magnitude gate (E16).

For each native 8x coverage pair, reconstruct the existing objective at zero
placement and at its saved full-strength, locally refined optimum. Define
`D = J(0) - J(k*)`, and also `D / max(J(0), 1e-12)`. The objective and its
coefficients are unchanged; `D` is not a new kerning formula. Compare how
well these signals rank pairs with recorded nonzero author kerning above
recorded zeros. AUC is 0.5 for random ranking and 1 for perfect ranking.
The comparison signal is the magnitude of the raw correction, normalized to
1000 UPM. No threshold or coefficient is fitted.

**Units:** AUC is a unitless ranking score, not a kern value: `.896` means
that a randomly chosen recorded-nonzero pair ranks above a recorded-zero pair
about 89.6% of the time by this signal. `D` is also a unitless difference of
objective scores; median `.049` is not `.049` font units. The actual kern
corrections are integer font units after final rounding. Their author error
is reported separately in the [Strength audit](strength-author-audit.md).

| Cohort | Pairs / recorded nonzero | AUC of `D` | AUC of relative `D` | AUC of raw magnitude |
|---|---:|---:|---:|---:|
| Native Glyphs captures of 46 frozen fonts, proportional subset | 304 / 150 | .896 | .873 | .894 |
| Founder, Startup, Taler, nine source masters, native subset | 63 / 49 | .843 | .844 | .886 |

There were no negative improvements: the saved fitted positions did not
score worse than zero under the reconstructed objective. The median `D` is
zero for recorded-zero rows in both cohorts, versus .049 and .074 for
recorded-nonzero rows. But absolute improvement adds almost no ranking
information on the 46 subset and is weaker than raw magnitude on the source
masters. This is consistent with the objective mostly expressing the size of
the proposed move, not independent confidence that a zero is visually right.
An AUC comparison alone does not prove formal redundancy; no new model is
integrated from this result.

These are already inspected development cohorts with selected pair
inventories. Author zero may mean missing records. The result is not a
perceptual or fresh holdout validation. The next research target should be
font-wide and spatial evidence that can distinguish two pairs with similar
raw correction but different visual need. Its feature and acceptance rule
must be specified before consulting new font author values. Keep final kern
values integer; retain fractional internal geometry and objective values.

[Aggregate output](objective-margin-ablation.json) and
[reproduction script](../../experiments/objective_margin_benchmark.py).
Private native masks remain in the sibling research-data archive.
