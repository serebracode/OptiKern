# Vertical profile of the white space between glyph fields

Status: descriptive experiment, not a new kerning objective. The production
kernel and Glyphs source fonts were not changed.

## Geometry and field interaction

Let `A(x,y)` and `B(x-k,y)` be the two registered silhouettes at horizontal
shift `k`. For a scanline `y` on which **both** glyphs have ink, define the
outer facing envelopes `r_A(y)` (rightmost pixel of A) and `l_B(y;k)`
(leftmost pixel of B). Their horizontal white corridor has width

`g(y;k) = l_B(y;k) - r_A(y) - 1` pixels.

This is a rowwise geometric measurement, not a distance between the boundaries
of two fields. The Gaussian fields have no hard external edge: in the current
implementation each contour votes into directional, finite numerical support.
The pair interaction density is approximately

`m_s(x,y;k) = W(x,y;k) * sum_i F_A,s,i(x,y) * sum_j w_ij F_B,s,j(x-k,y)`

where `W` is fractional white coverage and `w_ij` favors opposing directions.
The rowwise field interaction is `I_s(y;k) = integral_x m_s(x,y;k) dx`. For
the purpose of this diagnostic, we sum `I_s` over scales. The current model
then compresses the complete two-dimensional interaction into a scalar energy,
three broad vertical proportions and orientation/residual terms. It does not
retain the rowwise functions `g(y;k)` or `I(y;k)` in its objective.

`g` is undefined where either glyph has no ink at that height. When facing
envelopes overlap horizontally, the central corridor can vanish even though
there are white pockets elsewhere. Accents, counters, descenders and open
shapes therefore cannot be represented by one uninterrupted strip stretching
from an assumed top to an assumed bottom. The reference height in these
captures is 56 raster rows; the field integration extends beyond it.

## Native-capture diagnostic

`experiments/vertical_interaction_profile.py` reads private native captures
outside the repository and reports only derived aggregates. Values below are
for the first master, 80 px / em, native area coverage, zero shift. Gap is
minimum / median / maximum across the 56-row reference band, in pixels.

| Font | HH gap | AV gap | AT gap | HH/AV/AT interaction in facing corridor |
|---|---:|---:|---:|---:|
| Charot | 14/18/21 | 24/28/33 | 22/32/44 | 88.0% / 92.9% / 90.6% |
| Founder | 15/15/15 | 26/27/27 | 27/37/48 | 74.9% / 84.4% / 89.7% |
| Startup | 17/17/17 | 31/32/33 | 30/41/53 | 80.3% / 89.1% / 90.7% |
| Taler | 9/25/25 | 30/37/38 | 20/40/51 | 86.3% / 92.0% / 87.6% |

At a shift of -8 px in Charot, AV's gap is 16/20/25 and AT's is 14/24/36;
their current scalar energies are 0.880 and 0.707 respectively, against
HH's 0.848 at zero shift. The AV and AT differences are thus visible in both
the gap *shape* and the field interaction. These numbers alone do not tell us
which kerning is perceptually correct.

The full-field interaction outside the facing corridor is material (about
7–25% here), which helps explain why [the hard corridor ablation](authored-source-study.md)
regressed. An optical model should retain the full field while testing whether
the vertical *distribution* adds predictive information. Replacing the whole
interaction with the corridor width would discard contour orientation and
scale, and forcing the profile to equal HH row by row would incorrectly treat
all pairs as rectangular stems.

## Next falsifiable experiment

Predefine a small, normalized set of profile descriptors that is independent
of glyph names: distribution of `I(y;k)` over height; concentration of narrow
white passages; and the continuity of the open region. Add only one descriptor
at a time to the frozen objective. Evaluate on whole-family held-out folds,
then reserve independent fonts for final validation. Compare author-kerning
error, visually reviewed words, unsafe shifts and runtime. Reject a descriptor
if it only improves development fonts or duplicates existing energy/profile
terms. No manual reference pairs are required.

Reproduce the descriptive diagnostic (private capture remains outside Git):

```sh
.venv/bin/python -m experiments.vertical_interaction_profile \
  --capture /private/tmp/optikern-native-Charot-coverage-aa.json \
  --pairs HH,AV,AT --shift 0 \
  --svg /private/tmp/optikern-charot-vertical-interaction.svg
```

## D04: nearest points and local contact extent

The nearest two contour points alone define a minimum Euclidean clearance
`d_min`. The current model already computes this for safety and a small
close-contact penalty. The minimum does **not** describe how much contour
stays near that distance. A parallel vertical pair can have a long constant
gap; a vertical and diagonal pair can attain the same minimum at only one
short location and open elsewhere. An arbitrary `F=c` isocontour could define
an "edge" of a soft field, but changing `c` changes the answer. Contour
distance and the continuous field are less arbitrary measurements.

A synthetic same-minimum check in
`experiments/nearest_contact_diagnostic.py` uses one 61-row vertical stroke
and three right strokes with slopes 0, .25 and .5 horizontal pixels per row.
All three have 10 px nearest contour clearance. With a 2 px tolerance above
the smallest row gap, 61, 11 and 6 rows respectively are near the minimum.
The **existing** field model yields energies 1.211, 0.996 and 0.816. Thus the
field already distinguishes parallel from sloped contact at equal minimum
distance. This is a geometry sanity check, not a human preference judgment.

A possible incremental descriptor would be the length of contour whose
opposing partner lies within `d_min + epsilon`, jointly with opposing normal
angle, and assessed at multiple epsilon values. It must be evaluated
*conditional on* existing field energy and profile: if it adds no independent
predictive signal on held-out families, it should not enter the objective.
The existing research-only `shape_complexity.gap_samples` already retrieves
nearest owner points and their opposition; that code does not currently set
production kern values. [ElectricBubble](https://skosch.github.io/electricbubble/)
and [YinYangFit](https://skosch.github.io/YinYangFit/) also motivate using a
distance-and-orientation landscape rather than a single minimum, but neither
source establishes the above proposed descriptor as perceptually optimal.
