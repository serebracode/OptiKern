# Shape complexity and negative-space geometry — prototype 0.3

## Design

Treat every visible shape as a composition. No glyph identity, script, baseline crop, editing-component count, or fixed upper/middle/lower zone is required. A plain dotless-i-like stem and a branched Ж-like object must both be supported. Lower projections of Д, Щ and Ц, serifs, dots and marks remain in the full mask. Minimal complexity does not imply low field intensity.

At scale s, define a signed raster distance D = distance(outside) - distance(inside), smoothed with a Gaussian G_s. Local dimensionless curvature proxy is s * abs(div(grad(D_s)/norm(grad(D_s)))). Density = G_s * ink. Orientation disorder = 1 - sqrt((Jxx-Jyy)^2+4Jxy^2)/(Jxx+Jyy), with J the Gaussian-smoothed gradient structure tensor. Neither curvature nor disorder alone measures perceived complexity. The thinned skeleton supplies junction regions and endpoints; local width is twice the EDT radius at the nearest skeleton point. Junction density is the smoothed map of degree >=3 skeleton pixels. Skeleton is a raster thinning approximation, not an exact medial axis or a perceptually pruned skeleton. Small details are not deliberately pruned.

## Negative space

For registered non-overlapping shapes A,B, let d_A,d_B be distances to the nearest occupied pixel centers, and u_A,u_B the corresponding unit directions. Sample white points with abs(d_A-d_B) <= 0.75 pixel, d_A,d_B <= reach, and q=(1-u_A dot u_B)/2 >= 0.5. This approximates a two-owner bisector, not the entire white-space skeleton. No baseline limit. Gap width is d_A+d_B (pixel-center distance, not exact outline distance). Report q-weighted mean normalized by reach, coefficient of variation, mean opposition, and at each scale the mean and absolute contrast of the two facing points' shape descriptors. Width descriptor is normalized by scale. Exterior padding is added automatically.

## Objective

gap_loss = sum_j w_j * abs(feature_j - reference_j), averaging multiscale feature differences over scales. Weights must be explicit, finite, nonnegative, at least one positive. This is a candidate scoring term. It can later be combined with the directional-field energy objective, with independent ablations and calibration. The existing PairModel is unchanged. No coefficient has been established for perceptual relevance; complexity is not assumed to require more space. Do not equate the complexity of different glyphs or force the geometry of every gap to resemble a stem pair.

## Validation

Six new synthetic tests executed locally with NumPy 2.3.5, SciPy 1.17.0, scikit-image 0.26.0: simple versus branched skeleton; lower projection changes negative-space signature; translation/reflection of basic gap statistics; gap-width response, no-overlap/remote-gap guards; explicit objective recovers reference placement; separate mark and preserved hole. Full previous suite was not rerun in this iteration. No real-font complexity benchmark was run in this iteration.

## Limits

Raster resolution and skeleton thinning affect width, junction counts and curvature. Nearest-point ties can cause discretization asymmetry; reflection invariance was only tested for basic gap statistics, not every map. Sampling does not test visibility/occlusion, does not identify all counters or interactions, and hard reach/tolerance/angle thresholds can change results abruptly. Regularity, repeatability, symmetry, curvature sign, perceptual salience and true multi-object composition need further research. Scale is in pixels: compare at common normalized resolution or adapt by em/optical size. Do not discard terminal elements on size alone. Fit against designer-provided judgments before turning any descriptor into a default coefficient.

Run: python -m pip install -r requirements-research.txt
Then: python -m unittest discover -s tests -p test_shape_complexity.py -v
