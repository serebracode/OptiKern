# Geometry-first candidates, behavior-verified kerning classes

This supplements kerning-workflow-and-classes.md. Geometry analysis precedes the full logical pair matrix; final class membership is verified against the matrix. No hardcoded Latin/Cyrillic character lists in the core. No implementation or performance claim yet.

## Observations from upstream font sources

Spectral: https://github.com/googlefonts/spectral/blob/main/sources/spectral-regular.ufo/groups.plist
Inspected source groups (UFO @MMK_R corresponds to the physical left side of the glyph for LTR, @MMK_L to the physical right):
- @MMK_R_kern_H2 includes B D E F H I K L N P R and numerous variants.
- @MMK_R_kern_CYR_afii10055 includes Б В Г Е Ё И Й К Н П Р Ц Ш Щ Ы Ь Ю among others.
- @MMK_L_kern_CYR_afii10055 includes И Й Л Н П Ч Ш Ы Я and others.
- @MMK_L_kern_CYR_afii10021 contains Д Ц Щ Ң Ҷ (uni0414, uni0426, uni0429, uni04A2, uni04B6).
- E/F/L have different physical right groups.

Literata: https://github.com/googlefonts/literata/blob/main/sources/Literata.glyphs
Inspected kernLeft/kernRight attributes in the source.
- kernLeft I includes B D E F H I K L P R and variants (68 members).
- kernLeft uni0411 includes Б В Г Е Ё И Й К Н П Р Ц Ш Щ Ы Ь Ю and others (36 members).
- kernRight uni041D includes И Й Л Н П Ч Ш Ы Я among others (18 members).
- kernRight uni0426 contains Ц Щ Ң. Д (De-cy) has no explicit side group in the inspected source. This contrasts with Spectral.
- Greek Eta and Iota share GRK_Eta on both sides; Alpha has GRK_Alpha. Treat groups as design choices, not universal facts.
- Source group declarations are references for validation only. They are not imported as default rules. Literal group names and UFO/Glyphs conventions are adapter-level concerns. IBM Plex and Source Sans default trees inspected but group sources not extracted in this pass.

General references: https://handbook.glyphsapp.com/kerning/ and https://glyphsapp.com/learn/kerning/ . Their conventional side grouping is consistent with the examples.

## Proposed descriptor
For each eligible visible glyph and design location, describe left and right sides independently in coordinates normalized by UPM, aligned to common baseline and actual advance boundaries, not normalized to each glyph's bounding box. Keep actual sidebearing as a feature. Sample the facing ink intervals along height, occupancy/absence, signed distance and directional fields at multiple scales in side-relative coordinates. Include local ink thickness, curvature, normal orientation, density, topology near the side, and full vertical extents including descenders and marks. Do not equate missing ink with zero distance. A single extreme-x envelope cannot represent apertures, multiple disconnected contours, or holes. Preserve narrow protrusions using suitable resolution and separate max deviation / local extrema checks. Side geometry should describe the visible silhouette, independent of component structure and glyph names.

For side s and location l, define a normalized feature vector/map G_s(g,l). Candidate geometric distance is a weighted aggregate of normalized differences in individual features, including a worst-local-deviation guard. Calibrate feature scales and weights on held-out families, not guessed universal letter categories. Use nearest-neighbor search or conservative clustering to propose candidates; use common memberships across masters and requested locations. Geometrically different sides may still qualify by actual behavior; do not make approximate geometry a hard exclusion from final class search.

Pair behavior distance D_K is maximum difference across eligible partners and locations (also report robust aggregate). Final group merge requires reconstruction error, explicit zero handling, valid collision/clearance at compressed placement, and manageable exceptions. Complete linkage prevents chain merges. Geometry is a prior/secondary preference: among equally valid merges prefer more similar side geometry and fewer exceptions; compare geometry-guided vs behavior-only compression on held-out fonts. Do not set default weighting or tolerance without measurement.

## Performance and safety
Precompute side descriptors and candidate neighborhoods before pair analysis. Cache identical complete registered silhouettes with identical advances, scale, baseline, reference and model settings; exact reuse is valid only for identical solver inputs. Similar side envelopes are NOT proof of identical full-field interactions in current nonlocal solver, so approximate candidate classes may not replace the required verification. Future side-local field truncation or bounds must be validated before skipping pair computations. All logical matrix cells are evaluated, proven equivalent, or explicitly marked unsupported/unknown; never silently treat unknown as zero.

## Benchmark
Compare predicted pairwise co-membership separately per physical side with author groups from sources (precision/recall, adjusted Rand index, exception counts, group reconstruction error); author groups are one valid compression choice, not a unique truth. Include E/F/L, Greek Η/Ι, Cyrillic straight sides, Д/Ц/Щ and descenders, dotless i, alternate glyphs, identical visible outlines constructed from components vs merged paths. Test across weights and optical sizes. No language-based presets; writing-direction and shaping eligibility handled by adapters.
