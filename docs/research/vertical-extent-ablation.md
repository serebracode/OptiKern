# E18: one-number vertical extent of the field

Status: rejected research descriptor. The production kernel and Glyphs UI
are unchanged. This tests whether the spatial interaction suggested by the
vertical-field diagnostic adds information beyond the predicted kern size.

For each recorded-nonzero pair on native 8x Glyphs captures, integrate the
existing directional interaction across each raster row of the common
reference band. For row masses `I_y`, define effective height
`h_eff = (sum I_y)^2 / (N * sum I_y^2)`. It ranges from near zero for very
localized interaction to one for equal interaction on all `N` rows. Measure
it at the current model's rounded 89% placement. This is a dimensionless
descriptor, **not** a kerning value.

To test incremental information without glyph-name rules, fit two simple
linear diagnostic calibrations on the 46-font native subset's recorded
nonzero pairs: author value from predicted kern alone, or from predicted
kern plus `h_eff`. Hold out whole families while fitting. Then fit on all
46 development fonts and transfer unchanged to Founder, Startup and Taler.
The fitted coefficients are research diagnostics only; neither calibration
is proposed for the product.

| Check | Predicted kern only | Plus effective height |
|---|---:|---:|
| 46 native fonts, family-held-out, family-balanced MAE | 20.31 | 20.54 |
| Three authored families, nine native masters, MAE | 27.37 | 27.40 |

Errors are font units normalized to 1000 UPM. On the 46 native subset,
six families improve and eleven worsen with the added descriptor. The
median `h_eff` is .896 for AV and .899 for AT: this scalar does not capture
the different *shape* of their white-space profiles. The earlier geometric
near-contact measure separated these pairs, but that measure also failed to
explain signed errors within a pair label. A label-specific correction would
not be justified.

**Decision:** do not add effective height or its fitted coefficient to the
model. A next spatial experiment would need a predeclared profile shape or
font-wide rhythm comparison, with a new set of font families reserved before
looking at their author values. These already inspected fonts are development
evidence. The result says nothing conclusive about visual quality; an author
table is an empirical reference, not a perceptual ground truth.

[Aggregate results](vertical-extent-ablation.json) and
[reproduction script](../../experiments/vertical_extent_benchmark.py).
Private native masks remain outside Git.
