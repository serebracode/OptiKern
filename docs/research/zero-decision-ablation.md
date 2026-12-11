# E16: a raw-magnitude gate does not solve the zero decision

Status: rejected research ablation. The production kernel and Glyphs UI were
not changed. This follows the [Strength/author audit](strength-author-audit.md)
and tests the simplest possible replacement for a global user Strength:
automatically return zero when the model's raw correction is small.

## Declared experiment

At a fixed 70% blend, set the output to zero if the absolute raw correction
is below a threshold in normalized font units. Select the threshold from
0, 5, ..., 150 using the 46-font **binary full-inventory development** set,
minimizing all-pair author MAE. It selects **55/1000 em**. Apply that exact
threshold without refitting to four other saved cohorts, including the native
Glyphs subset on the same fonts and the three authored source families.
Also choose the threshold in family-held-out folds within the development
set. No outlines, author values or UI settings are changed.

| Cohort | Rows / nonzero | No gate MAE | Gate MAE | Nonzero MAE before → after | Newly suppressed nonzero rows |
|---|---:|---:|---:|---:|---:|
| Frozen 46, full binary inventory | 1075 / 411 | 17.99 | 15.85 | 28.32 → 30.44 | 138 |
| Same 46, native Glyphs eight-pair subset | 304 / 150 | 16.01 | 17.79 | 25.67 → 30.40 | 42 |
| Additional eight compiled samples | 244 / 74 | 12.53 | 11.05 | 26.30 → 30.50 | 25 |
| Founder/Startup/Taler, nine source masters, binary | 369 / 281 | 23.67 | 23.93 | 28.18 → 29.94 | 53 |
| Same source masters, native subset | 63 / 49 | 23.67 | 23.41 | 29.65 → 30.10 | 14 |

The gate reduces mistakes against recorded zeros, so pooled error improves in
some zero-heavy inventories. But it worsens every cohort's **nonzero-pair**
error and visibly suppresses genuine author-adjusted pairs. Within the 20
development families, family-held-out average MAE improves 17.80 → 16.18;
16 families improve and three regress. That does not transfer to the native
eight-pair subset on the *same* 46 font files (16.01 → 17.79). The subset's
different pair composition exposes the gate's dependence on inventory and
the proportion of recorded zeros. The additional eight and source families
were previously inspected in this research; they are transfer checks, not
fresh independent validation.

Author zero can mean absent kern data rather than an explicitly accepted
zero. This further limits both the apparent gain and any claim that a raw
threshold discovers visual no-kerning pairs. The candidate adds no useful
shape or field information: a small raw adjustment is not equivalent to
confidence that the correct value is zero.

**Decision:** reject the raw-magnitude gate. Do not remove the user control
by fixing Strength to 70% plus this threshold. The next zero-decision
experiment should measure the evidence in the optical objective itself,
for example the normalized improvement between zero placement and the fitted
placement, along with spatial interaction profile stability. Specify its
normalization and candidate rule before examining new author values; reserve
new font families for validation. A zero decision must be evaluated separately
for recorded nonzero and recorded zero pairs, and then reviewed in full text
in Glyphs. No mandatory hand-picked exemplar pairs are needed.

[Machine-readable results](zero-gate-ablation.json) and
[reproduction script](../../experiments/zero_gate_benchmark.py). The script
uses saved predictions and hash-checked public compiled fonts; it does not
recalculate the field or commit private raster captures.
