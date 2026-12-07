# Bounded white-space rhythm correction

Historical experiment E01: disabled by default after mathematical audit.
See [research register](research/README.md). Explicit weight 2 still reproduces
the experiment; the current production default is weight zero.

Revision `directional-field-rhythm-v2` retains the full directional contour
fields. It adds a local correction for a sustained, approximately uniform
white corridor. It does not recognize glyph names, read existing kerning,
train on the user's font, or optimize whole words jointly.

For each raster row in the reference body band where both glyphs contain ink,
let `g(y, dx)` be the horizontal distance between their facing ink envelopes,
minus one pixel. Define `G(dx) = 1 / mean(1 / (g(y, dx) + 1))`. The one-pixel
regularizer bounds reciprocal sensitivity on the registered raster. This
harmonic width distinguishes distributions with the same arithmetic area;
it is neither the closest outline distance nor a universal perceptual law.

The extra loss is `2 * min(coverage, reference_coverage) * abs(log(G/Gref))`.
It is enabled only when both cover at least 75% of the body band and the gap
interquartile range is no larger than the larger of the reference's range and
half the smallest field sigma. Its support is constant throughout the search.
If any collision-free candidate interleaves the facing envelopes, the corridor
term is disabled for that pair. Sparse signs and nonuniform openings retain
the field model. Full outlines still participate in the fields and collision
checks, including ink outside the reference body band.

First compute the original field optimum. Then, only for supported corridors,
minimize the augmented loss within `ceil(min(sigmas)/2)` raster positions of
that optimum. At the present size 80/sigmas 5,10 this is at most three pixels
(37.5 units per 1000 em). This bound is a smoothing-scale heuristic, not a
psychophysically measured constant. Both searches are exact on their respective
discrete grids; this does not claim a global augmented-loss optimum. The
nonnegative added term participates in pruning bounds. No stages are saved.

Both Test text and Whole font use this kernel. Strength scales the frozen raw
optimum, with the previous safety checks; changing Strength does not retune
this loss. Old-revision cached reports require Calculate again. The additional
pass uses at most seven positions at the present size; it does not add glyph
pairs to the chosen scope. Reports record the raw white-space diagnostic and
the original field shift.

## Validation and limits

The frozen 46-font run checks 1,399 supported pair observations against the
original raw baseline. Every new staged result agrees with exhaustive scoring
on its constrained grid. Progress remains monotonic. 194 raw predictions
change across the whole corpus, including controls and policy-excluded fonts.
The proportional, non-control subset has 1,075 observations and 157 changes.

Comparison with existing author kerning, units per 1000 em:

| Strength | Original | New |
|---|---:|---:|
| 35% | 17.94 | 17.46 |
| 89% | 20.23 | 21.52 |
| 100% | 22.14 | 24.14 |

At 35%, 27 proportional samples improve, 9 regress and 2 have equal aggregate
error. The report names every regression at each tested Strength. Weight 2
was chosen on the separate Charot diagnostic before the corpus sweep, not by
selecting the best pooled weight afterward. The sweep is descriptive, not
held-out training or proof of perceptual quality. The earlier unconstrained
width-equalization prototype was rejected because it over-tightened many pairs.

One additional proportional optimum reaches the search boundary: Inter Regular
LT. The normal worker holds boundary results for review rather than applying
them. Monospaced fonts and other excluded cases were measured as diagnostics;
these raw results do not override the tool's eligibility policies.

On the user's separate Charot diagnostic, raw AV/VA change from -87.5/-75 to
-125/-112.5; AT/TA stay -150/-175. At Strength 89%, these become approximately
-111/-100 and -134/-156. This is a candidate for native visual review, not a
claim that the spacing is definitively correct.

Raw results, per-sample regressions and staged/exhaustive checks:
[white-space46-results.json](benchmarks/white-space46-results.json).
Reproduce with:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.white_space_benchmark --font-dir /path/to/corpus46 --output docs/benchmarks/white-space46-results.json --workers 4
```

## Research grounding

[Hersch et al., 1995, Perceptually Tuned Generation of Grayscale Fonts](https://lspwww.epfl.ch/publications/typography/ptgogf_95.pdf)
models visual spacing with transformed contours, limited cavity depth, HH/nn
references and separate straight/curved border combinations. It supports
investigating perceived space, not this implementation's harmonic formula.

[Nakatsuru and Uchida, 2024, Learning to Kern](https://arxiv.org/abs/2402.14313)
compares pairwise and set-wise learning on existing font spacing. Set-wise
estimation benefits from other letters in the font, and whole-shape features
outperform side-only features. Its target is existing spacing rather than an
independent perceptual optimum. Our local shared-reference correction is not
that Transformer, nor a set-wise optimizer.

[Willis, ATypI 2020, Quantifying the assessment of letter spacing](https://atypi.org/presentation/quantifying-the-assessment-of-letter-spacing/)
discusses empirical assessment and test-specimen design. The presentation
abstract does not establish a formula for the AVA/ATA distinction.

Arnheim remains the conceptual motivation for directional balance. The new
formula, support thresholds and local bound are explicit engineering hypotheses
requiring native review across paragraphs, sizes, scripts and styles.
