# E15 preregistration: geometric choice among reference pairs

Hypothesis: a single HH/nn energy target loses information about facing-side
shape. For capitals use zero-kerning HH, HO, OH, OO; for lowercase use nn, no,
on, oo. For each actual glyph side, independently select the nearer of the
straight and round reference-side profiles. Profiles are 16 samples of facing
edge recession from the glyph's own global extreme, divided by ink height.
Choose the nearest profile by squared Euclidean distance, no fitted threshold.
The pair target is the corresponding reference pair's measured field metrics
at zero kerning. Mixed case uses the capital bank provisionally.

Compare baseline (HH/nn) and E15 on the same pair inventory, rasterization,
search, movement weight 2 and Strength 35/89/100. Use the already inspected
holdout8 cohort as **development** data, not a new independent validation.
Report nonzero author pairs separately and the selected reference per pair.
Reject if mean author error or worst-family behavior regresses. This is our
own deterministic hypothesis; Hersch's use of HH/nn motivates anchors but
does not supply or validate this four-reference selection formula.
