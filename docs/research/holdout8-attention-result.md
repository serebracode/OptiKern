# Independent holdout: equidistant attention E12

Four OFL families absent from the previous 46-font corpus were frozen before
author kerning was inspected: Old Standard, Rubik, Alegreya and Exo 2, at
Regular/400 and Bold/700. Variable sources were instantiated at fixed weight
coordinates. The [manifest](holdout8-manifest.json) records source URLs,
source and instance SHA-256, axes, 80px protocol and eligible pair list.
None of these fonts was used to choose E12's sharpness (4), movement weight
(2), reference pair (HH/nn), or evaluation strengths.

The matched run contains 8 font instances and 244 scored pair observations,
including 128 containing Cyrillic. Of these, 74 have nonzero author kerning.
There were no failed fits or search-boundary optima. Author values were
derived from HarfBuzz advances with `kern` on versus off; pair silhouettes
used Pillow BASIC with kerning disabled. This is a compiled-font benchmark,
not an in-app Glyphs visual review.
All eight compiled instances were also opened read-only in Glyphs, their
imported family/master inventories inspected, then closed without saving;
their file hashes were unchanged. Glyphs outline import alone does not turn
the external benchmark into a native visual-quality evaluation.

| Strength | Baseline MAE | E12 MAE | Baseline, nonzero author pairs | E12, nonzero author pairs |
|---|---:|---:|---:|---:|
| 35% | 14.41 | 14.98 | 40.07 | 43.35 |
| 89% | 13.30 | 13.81 | 24.99 | 30.27 |
| 100% | 14.43 | 14.26 | 26.14 | 29.66 |

Values are normalized to 1000 UPM after integer output. At 89%, E12 improves
Old Standard slightly (19.82 to 19.18), but regresses Rubik (10.37 to 10.50),
Alegreya (15.20 to 15.47) and Exo 2 (7.67 to 9.98). The small pooled 100%
benefit comes with worse results on the pairs with nonzero professional
adjustments. Cyrillic pair error at 89% falls from 11.46 to 11.07, while
ASCII Latin rises from 16.78 to 18.27; neither script subset is a complete
reading test.

**Decision:** E12 fails the independent author-kerning comparison at the
relevant 89% setting and on nonzero author pairs. Do not integrate it or tune
sharpness after viewing this holdout. The earlier 46-font improvement was
development evidence and did not generalize to this small independent set.
The result does not prove that the baseline is perceptually optimal; author
tables are a proxy, and the sample has only four families and a selected pair
inventory. A new model needs a new, separately frozen validation cohort.

[Per-pair predictions and timing](holdout8-attention-results.json) are
reproducible with `experiments.holdout_attention_benchmark`. Font binaries
and user source files are not committed. The installed Glyphs instrument and
`main` were not changed.
