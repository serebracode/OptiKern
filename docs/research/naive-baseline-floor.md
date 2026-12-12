# E25: geometric floor and the zero/nonzero split

Status: read-only benchmark on stored predictions, 11 December 2026. The
field model was not refitted. No production code, `main` or the installed
Glyphs instrument changed. Every font here is development evidence.

## Question

The [11 December decision](decision-2026-12-11.md) stops local field
ablations because their gains do not survive. Before another objective is
proposed, check a cheaper possibility: does the field model earn its
complexity at all, or does trivial geometry already match it on its own
yardstick, the error to author kerning?

## Method

Seven rules each equalize one statistic of the gap between two glyphs to the
same statistic of the pair's HH or nn reference at zero kerning. A row's gap
is the white run between the left glyph's rightmost ink and the right glyph's
leftmost ink in that raster row: `bbox` the bounding-box gap, `area` the sum
of row gaps, `mean_gap` their mean, `q25_gap` and `median_gap` row-gap
quantiles, `cap1.5` and `cap2` the sum with each row capped at 1.5 or 2
reference gaps. No coefficient is fitted.

The rules use the same pairs, author values, reference choice, Strength
blend and integer rounding as the field model, the same search limits
(−237.5 to 150 per 1000 em) and its minimum clearance. Row gaps come from a
binary raster at one pixel per font unit and ignore facing direction. Field
predictions are the stored movement-weight-2 raw values in the
[corpus results](../benchmarks/corpus46-results.json) and the
[eight-instance baseline](holdout8-attention-results.json). The 46-font field
run was repeated on this host: all 1,399 rows agreed. All 46 and 8 binaries
match the public manifest hashes.

Each method is scored at its own post-hoc best Strength in each column. The
score is split by whether the author kerned the pair: the proportional corpus
has 664 zero rows and 411 kerned rows of 1075, the eight instances 162 and 74
of 236. Zero rows are also split by whether any kern lookup of the binary
mentions the pair at all. Errors are in units per 1000 em, lower is closer to
the author.

## Result 1 — pooled, the field model beats every rule

| Frozen 46, proportional | Pooled best | Pooled MAE | Kerned pairs, best Strength | Kerned-pair MAE | Zero rows at that Strength | Within 20 units |
|---|---:|---:|---:|---:|---:|---:|
| No kerning | 0% | 20.61 | 0% | 53.90 | 0.00 | 84 |
| Field model, production | 51% | 17.24 | 74% | 28.25 | 12.24 | 166 |
| Bounding-box gap | 0% | 20.61 | 0% | 53.90 | 0.00 | 84 |
| Area | 2% | 20.57 | 50% | 23.09 | 26.76 | 221 |
| Mean gap | 23% | 19.97 | 47% | 19.18 | 26.56 | 249 |
| Median gap | 19% | 20.01 | 49% | 20.42 | 25.61 | 241 |
| 25% quantile gap | 0% | 20.61 | 60% | 24.88 | 31.61 | 186 |
| Area capped at 1.5 | 1% | 20.55 | 50% | 25.14 | 24.24 | 217 |
| Area capped at 2 | 11% | 20.46 | 48% | 23.46 | 24.21 | 220 |

| Eight comparison instances | Pooled best | Pooled MAE | Kerned pairs, best Strength | Kerned-pair MAE | Zero rows at that Strength | Within 20 units |
|---|---:|---:|---:|---:|---:|---:|
| No kerning | 0% | 17.97 | 0% | 57.31 | 0.00 | 12 |
| Field model, production | 73% | 12.94 | 87% | 24.85 | 8.52 | 35 |
| Bounding-box gap | 0% | 17.97 | 0% | 57.31 | 0.00 | 12 |
| Area | 0% | 17.97 | 46% | 27.64 | 23.25 | 36 |
| Mean gap | 1% | 17.88 | 46% | 16.16 | 21.90 | 48 |
| Median gap | 1% | 17.97 | 49% | 20.16 | 23.44 | 45 |
| 25% quantile gap | 0% | 17.97 | 50% | 28.09 | 24.95 | 30 |
| Area capped at 1.5 | 0% | 17.97 | 44% | 33.30 | 21.81 | 39 |
| Area capped at 2 | 0% | 17.97 | 45% | 28.11 | 21.62 | 37 |

Pooled, no rule comes within 2.7 units of the field model. The best of them,
the mean gap, improves on no kerning by 0.64 and only by shrinking to 23%.
The bounding-box rule has the wrong sign for sloped sides (AV: raw +58 against
an author mean of −68) and is the floor.

## Result 2 — the pooled advantage comes from pairs the author left at zero

On kerned pairs every rule except the bounding box is more accurate than the
production model, and the mean gap is the most accurate: 19.18 against 28.25
on the frozen corpus, 16.16 against 24.85 on the eight instances. Of the 35
proportional fonts with kerned pairs, a gap rule is the most accurate method
on 33 (mean gap 17, median 6, area 4, capped 4, quantile 2); the field model
leads on Cooper Hewitt and Merriweather. In the eight instances the mean gap
is below the field model on 7 of 8.

On zero rows the order reverses: 12.24 for the field model against 26.56 for
the mean gap. The rules kern round and irregular pairs that the authors left
alone (area rule, mean raw corrections: OO −33, HO −7, `@&` −96, `%+` −87),
which is what a gap statistic without facing direction must do.

That reversal is not only a missing-record effect. Of the 664 zero rows, 267
are pairs that no kern lookup mentions. On those the field model has 13.44
against 36.97 for the mean gap (51% and 47%); on the 397 rows with a record
it has 5.01 against 19.56. A recorded zero may still be a default cell of a
class table, not an approved zero.

The field model's largest kerned-pair error is correction that is too small.
At 74%, 156 of the 411 kerned pairs get less than half the author's
correction and 35 get the wrong sign. Its signed error on AV is +19.5 and on
VA +27.4; the mean gap at 47% has +12.6 and +13.5. PT Sans Caption Bold `Ту`
has author −139 against a production raw value of 0; PT Sans Bold `Ту` −128
against −50 raw.

## Result 3 — the movement penalty buys restraint with kerned-pair accuracy

| Field model variant | 35%: all / kerned / zero | All rows, best | Kerned pairs, best | Mean raw correction on kerned pairs |
|---|---|---:|---:|---:|
| Movement weight 0 | 19.99 / 30.04 / 13.78 | 19.88 at 25% | 23.94 at 58% | −68.1 |
| Movement weight 0.25 | 19.46 / 30.18 / 12.83 | 19.41 at 33% | 23.93 at 60% | −66.7 |
| Movement weight 0.5 | 19.22 / 30.64 / 12.15 | 19.19 at 33% | 23.91 at 60% | −65.2 |
| Movement weight 1 | 18.60 / 31.40 / 10.68 | 18.60 at 35% | 24.45 at 60% | −62.7 |
| Movement weight 2, production | 17.93 / 37.57 / 5.77 | 17.24 at 51% | 28.25 at 74% | −43.4 |
| Movement weight 4 | 21.16 / 54.23 / 0.69 | 20.61 at 1% | 53.90 at 1% | 3.9 |
| Movement weight 8 | 20.72 / 54.00 / 0.11 | 20.61 at 2% | 53.90 at 2% | 1.1 |
| Isotropic kernel, no penalty | 19.02 / 28.93 / 12.88 | 19.01 at 33% | 20.22 at 60% | −65.7 |

At the historical 35%, weight 2 lowers the pooled error from 19.99 to 17.93
and the zero-row error from 13.78 to 5.77, and raises the kerned-pair error
from 30.04 to 37.57. The weight was selected at 35% by an error in which zero
rows are 62% of the data; the fold agreement in the
[corpus report](../benchmarks/corpus46-report.md) is agreement on that
trade-off, not on kerned-pair accuracy.
PT Sans Caption Bold `Ту` has author −139: weight 0 gives −162.5, weight 1
−137.5, weight 2 gives 0.

Without the penalty the isotropic kernel scores lower than the directional
kernel on all three columns. An isotropic kernel with the penalty was not
measured, as the corpus report already notes.

## Result 4 — the field model as the decision, a rule as the value

`hybrid` keeps the field model as the decision to kern (its raw correction is
nonzero and at least a gate) and takes the value from the mean gap at a
second Strength. Gate and Strength are chosen on the other families.

| Model | Frozen 46, family-held-out | Chosen on all 46 | Pooled | Kerned pairs | Zero rows |
|---|---:|---|---:|---:|---:|
| Field model, Strength only | 16.36 | 51% | 17.24 | 31.54 | 8.40 |
| Mean gap, Strength only | 20.27 | 23% | 19.97 | 31.23 | 12.99 |
| Hybrid, gate and Strength | 15.51 | 37.5 and 38% | 14.83 | 25.35 | 8.32 |

The hybrid is below the field model on 13 of 20 held-out families. With the
numbers chosen on the 46 it scores 11.41 on the eight instances against 13.59
for the field model at its own corpus-chosen 51% and 12.94 at its best 73%.
Its gain is on zero rows; on kerned pairs it stays between the two (27.45
against 24.85 and 16.16), because the gate also rejects pairs the authors
kerned. This is a lead, not a candidate: two numbers chosen on development
fonts, scored against an author table.

## Result 5 — raster resolution does not explain the kerned-pair result

The field predictions above come from the installed binary 80px backend.
[E05](authored-source-study.md) found that its raw optima move between 80 and
160px. The 46-font field run was therefore repeated at 160px
(`experiments.frozen_corpus --size 160`, same corpus and weights) and compared
with the stored 80px results by `experiments.resolution_check`, each font with
itself, on kerned pairs only.

| Fonts in the 160px results | Kerned rows | Field 80px | Field 160px | Mean gap | Kerned rows whose raw field value changed |
|---|---:|---:|---:|---:|---:|
| All 46 (35 with kerned pairs) | 411 | 28.25 at 74% | 27.75 at 76% | 19.18 at 47% | 222 of 411 |

The finer raster changes the raw field value in 222 of the 411 kerned rows,
by 4.9 units on average, and moves the kerned-pair error by half a unit. The
distance to the mean-gap rule stays above eight units. The unpenalized field
moves from 23.94 to 23.87 on the same rows. This is not the coverage
backend of E07–E09; it is the same binary threshold at twice the resolution.
[Resolution report](resolution-check.json).

## Decision

1. No production change.
2. Report zero and kerned rows separately from now on. Do not select a
   regularizer, a Strength or a candidate on the pooled number: it rewards
   predicting less. [E16](zero-decision-ablation.md) and
   [E17](objective-margin-ablation.md) tested zero gates; this shows the
   pooled metric itself favors them.
3. Treat *whether to kern* and *by how much* as two questions. The field
   model is useful evidence for the first. For the second its answer is
   behind a one-line rule in both cohorts, and behind its own isotropic
   variant.
4. In the blinded text evaluation add two arms: the mean gap at 47% and the
   hybrid. They differ from the production model in a known way. Bold and
   narrow styles are under-kerned by the production model (PT Sans Bold,
   Narrow Bold and Caption Bold `Ту`: author −105 to −139 against 0 to −25 at
   51%). Round and irregular pairs are kerned by the rule where the authors
   did not kern. Which of these the designer sees is the observation the
   author table cannot supply.

## Limits

- Author kerning is an empirical reference, not perceptual truth. A zero may
  be a missing record, not an approved zero.
- Every best Strength and both hybrid numbers are post-hoc or
  family-held-out; none is a validated setting.
- Field predictions are the installed binary 80px backend, not the coverage
  refinement; Result 5 checks the raster size alone.
- Three of the 38 proportional fonts have no kerned pairs and do not enter
  the per-font count.
- The eight instances were inspected in E12 and E15; they are a transfer
  check, not a blind set.
- No blinded visual comparison has been run.

## Reproduce

```sh
.venv/bin/python -m experiments.naive_baseline_benchmark docs/benchmarks/corpus46-results.json \
  --font-dir ../OptiKern-research-fonts/corpus46 \
  --manifest docs/benchmarks/corpus46-manifest.json --output docs/research/naive-baseline46.json
.venv/bin/python -m experiments.naive_baseline_benchmark docs/research/holdout8-attention-results.json \
  --font-dir ../OptiKern-research-fonts/holdout8 --holdout \
  --field-strength 51 --gate 37.5 --value-strength 38 --output docs/research/naive-baseline8.json
```

The first command needs no field run when the stored corpus results are used;
`experiments.frozen_corpus` reproduces them in about six minutes with six
workers. For the resolution control:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.frozen_corpus \
  docs/benchmarks/corpus46-manifest.json --font-dir ../OptiKern-research-fonts/corpus46 \
  --size 160 --workers 6 --output /path/to/results160.json
.venv/bin/python -m experiments.resolution_check /path/to/results160.json docs/benchmarks/corpus46-results.json \
  --font-dir ../OptiKern-research-fonts/corpus46 --output docs/research/resolution-check.json
```

[Frozen 46 report](naive-baseline46.json) and
[eight-instance report](naive-baseline8.json) hold every pair prediction,
its record status, the per-family folds and the per-pair split.
