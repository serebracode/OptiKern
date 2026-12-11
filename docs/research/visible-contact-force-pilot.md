# First visible contact and horizontal force

Status: exploratory research, 11 December 2026. **Synthetic checks pass; the font pilot does not justify replacing the current model.** The OptiKern kernel and Glyphs tool are unchanged.

This [separate solver](../../experiments/visible_contact_force.py) follows the proposed change to the [all-neighbor pilot](force-equilibrium-pilot.md). It casts five rays in the outward half-plane of each sampled contour normal. A ray stops at its first own-contour or opposite-glyph hit; only the latter contributes. Both glyphs emit rays and the two force estimates are averaged. Directed and uniform controls use the **same rays, visibility, repulsion, attraction, metrics and collision gate**. Only ray weights change: a 30° Gaussian around the normal versus equal weights. Weights sum to one over every emitted ray, including blocked rays.

Each visible hit contributes `(A/ρ·exp(−d/ρ) − B/λ·exp(−d/λ)) · |ray_x| · ray_weight · contour_length`. The amplitude ratio is inherited from the earlier isolated-contact calibration. This is a deliberately defined *force* and need not equal the derivative of an energy when visibility changes with shift. We scan all integer shifts from −19 to +12 px and accept only a positive-to-nonpositive force crossing with at least 8 active contour pixels (0.1 em at the fixed 80 px/em raster). A collision or insufficient visible contact cannot become a solution. No sign crossing returns `undefined`; boundary values are never silently selected. Parameters `ρ=2`, `λ=8`, and each font's prior `HH`-derived `d₀` are unchanged from the first pilot.

## Checks

Two parallel raster strokes of lengths 30 and 60 px gave the same shift, **−12 px**, with every-pixel and every-second-pixel contour sampling. Their final raster gap is about 4 px against the isolated-contact `d₀=5` px; the one-pixel difference reflects raster ray steps and finite stroke ends. A shape with no opposite ink returns `undefined`. These are covered by [focused tests](../../tests/test_visible_contact_force.py).

| Font | Pair | Author | Directed | Uniform |
|---|---|---:|---:|---:|
| PT Sans | HH / AV / AT / To | 0 / −45 / −67 / −128 | −12 / −112 / −112 / −125 | −25 / −112 / −112 / −138 |
| Spectral Regular | HH / AV / AT / To | 0 / −80 / −30 / −50 | +112 / −125 / −25 / undefined | +112 / −125 / −25 / undefined |
| Inter Regular | HH / AV / AT / To | 0 / −75 / −88 / −87 | −12 / −150 / −175 / −188 | −25 / −150 / −175 / −188 |

Rounded integer font units per 1000 em. Exact author values, force curves, active lengths, ray counts and leading contacts are in [JSON](visible-contact-force-pilot.json). Spectral `To` has only about four pixels of active contour around its apparent sign crossing, so it is recorded as **undefined**. This repairs the false certainty of the first pilot's positive boundary result, but not the optical prediction.

Of nine non-`HH` pairs, eight receive a result. On those eight, directed and uniform mean absolute author errors are **53.6** and **54.4** units. Seven of their eight predicted shifts are identical. On the five AV/To pairs with both a force result and a saved current-core prediction, errors are **58.3** directed, **59.7** uniform and **26.3** current OptiKern. The shared-pair subset is tiny and already inspected; author kerning is an empirical comparator, not perceptual truth.

The first-visible-contact mechanism passes the basic length and sampling check, but **normal-centered ray weighting has not shown a useful advantage over equal ray weights** in this pilot. Spectral `HH` still opens by 112 units; Inter AV/AT/To still close too much. Missing contacts are now explicit. The next step is not tuning the radii on these fonts. A future version needs a separately justified way to set whole-font density and rank text-level placements. Its evidence should come from the planned blinded specimens and new families, with undefined pairs included in coverage statistics.
