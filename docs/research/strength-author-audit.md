# Author-kerning comparison after the vertical/contact diagnostics

Status: read-only audit, 2026-12-10. No new kern values were inferred for
these reports. The vertical profile and nearest-contact experiments are
descriptive geometry diagnostics; they have **not** changed the product model.
This audit asks how close the existing field predictions are to saved author
kerning and whether a single user-facing Strength is defensible.

## Matched cohorts and method

Strength linearly blends each model correction from zero and rounds the final
font-unit value. Author comparisons below are mean absolute errors normalized
to 1000 UPM. **A value of 24 here means 24/1000 em**, which is about 2.4 px
if the em is rendered 100 px high; it is not .024 of one font unit. At UPM
1000, an authored -100 versus predicted -78 is a 22-unit difference, about
2.2 px at that display size. Fonts with another UPM are converted to the
common 1000-em scale for comparison, so table values can be fractional even
though the kerning written into each font is an integer. The existing raw
predictions were reused at 35, 60, 70, 80, 89
and 100%; the model was not refitted. [The reproducible script](../../experiments/compare_strength_corpora.py)
also evaluates 0 and 50%, reports separate zero/nonzero author rows,
family-balanced results and the post-hoc best integer setting from 0 to 100.
Those post-hoc minima **must not** be treated as validated defaults.

| Cohort | Observations / nonzero | 0% | 35% | 60% | 70% | 80% | 89% | 100% | Post-hoc minimum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen 46, full binary inventory | 1075 / 411 | 20.61 | 17.93 | 17.41 | 17.99 | 19.00 | 20.22 | 22.21 | 51% |
| Same 46, native Glyphs, eight pairs | 304 / 150 | 33.14 | 23.38 | 17.28 | 16.01 | 15.77 | 16.25 | 17.75 | 81% |
| Independent eight, compiled binary | 244 / 74 | 17.38 | 14.41 | 12.71 | 12.53 | 12.77 | 13.30 | 14.43 | 73% |
| Founder/Startup/Taler, nine source masters, binary | 369 / 281 | 48.03 | 30.20 | 22.99 | 23.67 | 25.66 | 28.28 | 32.11 | 62% |
| Same source masters, native subset | 63 / 49 | 53.98 | 33.30 | 23.32 | 23.67 | 24.21 | 24.98 | 27.98 | 60% |

The second and fifth rows contain selected pairs, not new full inventories.
The native 46 subset has eight pairs per font (AV, VA, AT, TA, HO, OH, no,
oo), excluding monospaced fonts from the author score. Its author values
were reconstructed from hash-pinned OFL binaries using HarfBuzz with `kern`
on/off. On the 184 pairs overlapping the older compiled report, the largest
author-value discrepancy was only .005 normalized units. Native masks and
the numerical worker were produced from Glyphs; this is still an author-table
comparison, not a blinded visual judgment. The three authored source families
use resolved Glyphs kerning records. Their source masters, not named
instances, are compared.

## Where the current model is closest

At 89% on the native 46-font subset, the 150 pairs with **nonzero** author
kerning have MAE 24.34 normalized units; 39/150 are within 10 units and
75/150 within 20 units. The closest families with at least
four such observations are Fira Sans (13.5; 4 pairs), Lato (15.62; 4), Inria
(16.75; 8), Gentium Plus (16.85; 4) and Noto (17.88; 8). These are small
family inventories; the larger PT Serif family has 20.54 over 24 nonzero
observations. Examples of close individual matches include Inria Sans AT
(-65 author, -65 model), Lato AV/VA (-54, -55.5 normalized) and Inter Regular
AV/VA (about -74.7, -77.6). An individual exact match is not proof of a
family-wide fit.

Across the same 38 proportional font files, the nonzero-pair MAE is 21.96
for AT, 23.28 for TA, 23.99 for AV and 28.95 for VA (35 observations each).
The mean signed error `model - author` is -7.65/-7.46 for AT/TA (model tends
to be more negative) and +17.07/+24.30 for AV/VA (model tends to be less
negative). This tendency resembles the Charot complaint, but the per-family
sign varies; it does not license a fixed rule for those glyph names.

The independent eight-file holdout at 89% is closest on nonzero pairs in
Exo 2 (15.62; 21 observations), then Rubik (21.33; 12), farther from
Alegreya (29.81; 26) and Old Standard (32.67; 15). These data were first
independent for E12, but have already been inspected in this research; they
are now development evidence for any new Strength policy.

The native authored-source subset is closer on AV (26.11 across nine masters)
than on AT (51.33 across nine), and on VA (28.56) than TA (56.17 across six).
For example, Founder Thin AV is -80 author versus -84 model at 89%, and
Startup Medium AV is -100 versus -99. But Founder Thin AT is -100 versus
-178 and Startup Thin AT is -110 versus -211. Conversely, Founder Heavy AT
is -80 versus -22. The direction of AT error reverses by style. The native
source subset is narrower than the 369-row binary study and cannot replace
its total score.

## Nearest-contact check on real specimens

The previous synthetic experiment showed that parallel and sloped edges can
have the same minimum distance while sustaining different amounts of nearby
contact. [A native 46-capture diagnostic](../../experiments/nearest_contact_corpus.py)
now measures, at the model's 89% placement, both boundary pixel counts within
two raster pixels of the pair's minimum Euclidean clearance. It divides their
mean by the reference height. This is a dimensionless *contact extent*; it
is not a perceptual law or a new objective.

| Nonzero author pair | Observations | Median contact extent | Median minimum clearance, px | Spearman(contact extent, signed error) |
|---|---:|---:|---:|---:|
| AV | 35 | .964 | 14.81 | +.088 |
| VA | 35 | .955 | 14.52 | -.135 |
| AT | 35 | .196 | 10.00 | -.068 |
| TA | 35 | .188 | 9.77 | -.059 |

Thus the new measurement distinguishes long and short near-contact regions
on real fonts too. **Within each pair label**, it has weak association with
the direction of the model's error. It may duplicate information already in
the full directional field; these descriptive correlations cannot establish
an independent benefit. The actual field model already distinguished equal
minimum distances in the synthetic check. No nearest-point correction is
integrated.

## Strength and interface decision

Strength is a global amplitude blend, not a parameter that changes the
perceptual objective. In the full 46-font inventory, 664/1075 author values
are zero: those rows penalize stronger false corrections, while the 411
nonzero rows have a post-hoc minimum around 74%. On the independent eight,
the corresponding descriptive minima are 73% over all rows and 87% over the
nonzero rows. A zero in a compiled font can mean *no kerning record*, rather
than an expert-approved zero. It must not be used as unquestioned ground
truth for a universal threshold.

There is **no defensible single automatic percentage yet**. A fixed value
chosen from these tables would depend strongly on pair inventory, renderer,
font category and the fraction of unrecorded pairs. Nor can a single slider
repair the opposite AV/AT errors in one font. For the eventual product, remove
Strength as the main quality dial once a zero-versus-nonzero decision and the
relative pair values have passed independent visual evaluation. Keep it as a
research/diagnostic control while those model decisions remain unresolved;
do not silently fix it to an in-sample optimum or change the current Glyphs
UI in this research-only branch.

Machine-readable summaries: [Strength comparison](strength-author-audit.json)
and [contact diagnostic](nearest-contact46.json). They contain aggregate
derived values, no private raster masks. Reproduce with the frozen files and
private captures at the paths used in this research:

```sh
.venv/bin/python -m experiments.compare_strength_corpora \
  --font-dir /private/tmp/optikern-corpus46 \
  --output docs/research/strength-author-audit.json
.venv/bin/python -m experiments.nearest_contact_corpus \
  --font-dir /private/tmp/optikern-corpus46 \
  --capture-dir /private/tmp \
  --output docs/research/nearest-contact46.json
```
