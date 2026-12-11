# E24: can nearest mark-to-neighbour distance predict exceptions?

Status: diagnostic rejection of a simple proximity gate; no kernel change.
At the rounded model placement of the corresponding base pair, isolate the
upper ink in the accented glyph and measure Euclidean distance to the
neighbouring full outline. For comparisons where both author kerns are
nonzero, label a changed author kern when the base-to-accent difference is
at least 0.5 normalized units. AUC evaluates how well *smaller distance*
ranks changed above unchanged. This is a descriptive development-set AUC,
not family-held-out validation of a fitted classifier.

| Group | Changed / both recorded | Median minimum distance, changed | Unchanged | AUC |
|---|---:|---:|---:|---:|
| All six base pairs | 105 / 796 | 8.00 px | 14.76 px | .762 |
| To | 48 / 126 | 8.00 px | 9.90 px | .598 |
| Ta | 55 / 126 | 8.25 px | 8.00 px | .476 |

The pooled AUC mostly distinguishes uppercase-base from lowercase-base
pairs. **Within `Ta`, proximity is worse than chance; within `To`, only
weakly informative.** The 10th-percentile distance performs similarly
(.474/.593 for `Ta`/`To`). A fixed nearest-point cutoff would therefore
route many real exceptions incorrectly. The upper mask is a height-defined
synthetic region, not semantic mark segmentation; this also limits the
interpretation.

The next candidate needs interaction *structure*, style context and a
font-wide target, while preserving the original contour for safety. Do not
add a Unicode case branch, pair-name branch or nearest-distance threshold
from this evidence.

[Derived measurements](mark-proximity-diagnostic.json) and
[reproduction script](../../experiments/mark_proximity_diagnostic.py).
