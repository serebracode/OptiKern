# AV and AT: author kerning versus final white space

Status: descriptive research, no change to the OptiKern kernel or Glyphs UI.
This checks whether the Charot AVA/ATA mismatch is peculiar to one font.

## Measurement

Use the native Glyphs 8x coverage captures for 38 proportional compiled OFL
styles from the frozen 46-font set and nine masters of Founder, Startup and
Taler. Add eight other fixed-weight OFL instances rendered with Pillow BASIC
and HarfBuzz; their binaries are hash-pinned. For every AV and AT pair, take
the median horizontal white corridor across rows of the common body band
where both silhouettes have ink. Add the author kern in 80 px/em raster units
to obtain the *final* median gap. This is a geometric envelope statistic, not
an exact contour distance or a perceptual judgment. Font-unit kerning values
are normalized to 1000 UPM before comparisons. The existing model predictions
are evaluated at 89% where saved; no inference is rerun.

For native captures, also evaluate the existing directional field energy at
each **author** placement, divided by the unkerned HH reference energy from
the same font/master. The eight compiled holdout instances use the binary
field and nearest pixel placement, so their energy values are a separate
renderer diagnostic. No reference value or coefficient is fitted.

| Source | Styles | Author AT kern more negative than AV | Author AT final gap wider than AV | Median author gap difference, px | Model AT final gap wider | Median model gap difference, px | Author AT field energy below AV |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen 46 proportional subset, native Glyphs | 38 | 18 (17 reverse, 3 equal) | **38/38** | 3.59 | 33/38 | 1.94 | **38/38** |
| Founder/Startup/Taler, nine native masters | 9 | 2 (6 reverse, 1 equal) | **9/9** | 5.80 | 9/9 | 1.48 | **9/9** |
| Additional OFL instances, compiled renderer | 8 | 4 (4 reverse) | **8/8** | 3.22 | not calculated | — | **8/8** |
| Charot Regular, designer's recorded preference | 1 | 1 | 1/1 | 3.20 | 0/1 | -0.48 | 1/1 |

The model's AV/AT final-gap difference is smaller than the author's in 31/38
open-source native styles and all nine authored masters. Charot at the
designer's preferred values has AV≈20.0 px and AT≈23.2 px; OptiKern at 89%
has AV≈21.76 px and AT≈21.28 px. This is the visible reversal reported by
the designer. In PT Sans, the author kern is AV=-45, AT=-67 yet final AT is
4.74 px wider than AV; the model (-34/-89) leaves only 2.10 px. In Spectral
Regular the author kern is AV=-80, AT=-30, while the model uses -101/-108
and reverses the final gap ordering (-1.56 px versus the author's +3.00 px).
The kern *numbers* can therefore move in either direction while the final
white-space relationship remains the same in this sample.

At the author placements, median AV/AT field-energy ratios to HH are
**1.004/.847** in the 38 native OFL styles, **.985/.794** in the nine native
authored masters, **.995/.866** in the eight compiled instances and
**1.038/.860** in Charot. AT is lower than AV in every measured style.
The current leading energy term asks both pair types to approach the same
HH/nn reference energy. These data support a concrete explanation for
overclosing AT: its author-approved spacing can naturally have lower field
interaction than AV. This is evidence against an unconditional single target,
not proof that any fixed AV/AT ratio is universally correct.

## Consequence for research

Do not add glyph-name exceptions or force an AV/AT ratio. The next candidate
must derive a target from the actual contour/negative-space geometry and the
font-wide system. A valid test must show that it predicts the target-energy
difference *before* reading author kerning, improves author and visual
comparisons on newly reserved families, and does not regress other pair
shapes, scripts, or runtime. A simple median-gap penalty alone would discard
orientation and pockets; previous visible-corridor and one-number vertical
extent ablations already failed. This AV/AT corpus is now development
evidence, not fresh validation.

[Per-style derived values](av-at-author-geometry.json) and
[reproduction script](../../experiments/av_at_author_geometry.py). Private
outline captures and original authored fonts remain outside Git.
