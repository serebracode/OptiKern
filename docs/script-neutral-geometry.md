# Script-neutral composite geometry

## Mandatory design constraints

The model is geometry-first, not Latin-first. All scripts, figures, punctuation, icons, arbitrary masks and unencoded glyphs are valid core inputs. The same visible silhouette at the same origin and scale must produce the same result regardless of Unicode, glyph name, contour ordering, or how the author assembled components. Resolve component transforms, fill rules and overlaps before sampling; do not treat editing components as independent physical sources. Preserve enclosed counters, apertures and detached marks. A visible glyph is a composition of local geometry; no semantic stroke segmentation is required.

Four levels: local descriptors -> composed glyph field -> inter-glyph interaction -> sequence equilibrium. The last is not implemented. Geometry descriptors are continuous spatial maps, not a single class per glyph.

Implemented in local_geometry.py: Gaussian-smoothed ink fraction at selectable scale, edge strength, outward normal components, orientation coherence from the smoothed gradient structure tensor (eigenvalue difference / sum), connected ink regions and enclosed white regions (8-connected foreground, 4-connected background). Coherence is orientation alignment, not directional polarity. Density is ink fraction, not a validated visual weight. Local normal/strength maps do not yet measure curvature or stroke thickness explicitly. The existing interaction solver is unchanged: descriptors are diagnostic, not yet coefficients of the force field. Compare density and coherence weighting against baseline before adopting either.

## Reproduce

python -m pip install -r requirements-research.txt
python -m unittest discover -s tests -v
python -m experiments.multiscript_probe /path/to/font.ttf

Optional pairs after the font path, e.g. НН ЖА ФО ДЛ ЙЁ їў. The probe accepts two Unicode codepoints per pair, checks cmap to avoid .notdef, rasterizes independently at a common baseline, reports topology and interaction at -3, 0, +3 px. Unsupported codepoints are reported, not silently substituted. Complex-script shaping, mark attachment, vertical writing and glyph-ID enumeration are future adapter tasks, not promises of current support. Fixed raster canvas and threshold are research simplifications. Core masks already support arbitrary shapes.

## Observations (2026-12-05)

10/10 unit tests passed locally (6 previous + 4 new). Noto Sans Regular, 64 px, 18/19 pairs evaluated; arrows unsupported in this font. All nine Cyrillic pairs evaluated. Unshifted energy: HH and НН 0.997; ЖА 0.795; ФО 0.888; ДЛ 0.829; ЩУ 0.852; ЙЁ 1.038; їў 0.962; ЯТ 0.732; ГА 0.473. Greek ΛΩ and ΑΤ, figures 18, symbols %+, (), @& also evaluated. Й/Ё and ї/ў detached parts detected; Ф two counters. ФО energy at -3, 0, +3: 0.884, 0.888, 0.817 (nonmonotonic); retain as a regression case for future field design. ЖА and ДЛ rejected at -3 by collision/clearance guard. These are smoke-test measurements, not proof of correct kerning. Do not equate the target across case, scripts, symbol classes or writing systems without evidence.

Next experiments: add explicitly measured curvature, local stroke width and visibility-aware propagation; compare separate density/coherence hypotheses with ablations; benchmark Cyrillic and Latin from the outset, Greek, other scripts and arbitrary forms where available, diverse masters and topology. For complex scripts use shaped glyph IDs and positioning, not naive Unicode pairing. Distinguish between glyph geometry, reading conventions and target spacing calibration. No font mutation or universal optical target yet.
