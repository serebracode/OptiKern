# E21: matched accented pairs across the frozen 46 fonts

Status: research diagnostic; no production change. The pair list and method
were [committed before author values were read](height-accent-plan.md). The
38 proportional styles across 20 families supply 912 base-to-accent
comparisons, all rendered with the same 80 px/em binary pipeline and the
unchanged field solver at 89% Strength. The eight monospaced styles are kept
as separate diagnostics. All source binaries passed their pinned SHA-256
checks. Kerning values are integers in native font units and normalized to
1000 UPM for this report.

| Base pair | Comparisons | Author delta unchanged | Model-vs-author delta MAE | Always inherit base: delta MAE |
|---|---:|---:|---:|---:|
| AV | 152 | 147 | 5.72 | 2.06 |
| VA | 152 | 147 | 5.20 | 2.59 |
| AT | 152 | 148 | 5.15 | 1.28 |
| TA | 152 | 148 | 4.30 | 1.55 |
| To | 152 | 90 | 18.20 | 13.80 |
| Ta | 152 | 83 | 22.05 | 13.58 |
| **All** | **912** | **763** | **10.10** | **5.81** |

The fourth column measures `|model(accent)−model(base) −
[author(accent)−author(base)]|`. The last column is a diagnostic of blindly
copying the base kern, **not** a proposed rule. Among 763 unchanged author
pairs, the model moves 292 accented variants by more than 10 normalized
units. Median accent top rises 16 raster pixels above the base glyph.

An author delta can be misleading if the accented pair simply has no kern
record. Restricting to comparisons with **nonzero author kern on both base
and accented pair** gives 796 observations. Of 544 uppercase-base
comparisons, 542 share the base kern; the model's mean delta error is 2.95.
Of 252 `To/Ta` comparisons, 103 have changed author kern; mean delta error
is 16.28 for the full model versus 9.97 for blind inheritance. The model
gets the change direction right in only 61 of those 103. Such changed values
occur in several families, prominently PT Sans and PT Serif, not only one
font. In PT Sans Regular, `To→Tö` changes author kern −128→−99 and model
−89→−67; for `Ta→Tä`, author −105→−77 while model −89→−45.

**Conclusion:** geometric height matters, but case is an unreliable switch.
Upper accents here usually preserve the base pair. A mark above a lowercase
body can approach the neighbouring capital's overhang and legitimately
change the required distance. Copying all accented values or letting the
whole-field energy react to every mark is unsupported. The next candidate
should measure whether *the added mark itself* enters the facing interaction
region, while retaining full-outline collision checks. This cohort is now
development evidence; a candidate must be checked on newly reserved
families and in text specimens.

[Aggregate and per-pair results](height-accent-results.json) and
[reproduction script](../../experiments/height_accent_benchmark.py).
Private font binaries remain outside Git.
