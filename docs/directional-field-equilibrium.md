# Directional field equilibrium — research prototype 0.1

Historical note for the first research prototype; the measurements below describe that stage. The current test build adds a movement penalty (default 2.0), a Glyphs window and a preview on a separate font copy. See README.md and benchmarks/corpus46-report.md.

## Hypothesis and prior art

Arnheim's dynamic balance and directional tension motivate this experiment, not a literal physical law. Field, Hayes & Hess's association fields support orientation-sensitive contour grouping, but do not validate a kerning objective. Sebastian Kosch's ElectricBubble and YinYangFit already explore field interaction, perceptual normalization, oriented filters and letterfitting; we do not claim those concepts as novel. This independent implementation uses outward contour-normal channels and explicitly measures local vector compensation and vertical distribution. Whether this adds predictive value is unknown. No third-party project code is incorporated.

References:
- Rudolf Arnheim, Art and Visual Perception (1954; revised 1974).
- Field, Hayes & Hess (1993), Contour integration by the human visual system: evidence for a local association field. https://doi.org/10.1016/0042-6989(93)90156-Q
- McManus et al., Arnheim's Gestalt theory of visual balance: examining the compositional structure of art photographs and abstract images. https://pmc.ncbi.nlm.nih.gov/articles/PMC3485801/
- Kosch, ElectricBubble (2019): https://skosch.github.io/electricbubble/
- Kosch, YinYangFit: https://skosch.github.io/YinYangFit/

## Model

Input: two registered binary raster silhouettes, with a common reference band and baseline. Outward gradient of a lightly smoothed ink mask is distributed among eight directed normal channels using positive dot product to the fourth power, normalized to local gradient magnitude. Convolve each channel with an outward half-elliptical Gaussian at each of two scales. Normal spread is 1.5 times tangential spread by default. These choices are tunable hypotheses, not physiological measurements.

For directions n_i, n_j, use W_ij = ((1 - n_i dot n_j)/2)^2. In white pixels, pair contribution is P_ij = A_i B_j W_ij. Let m = sum P_ij. Interaction at each scale is sum(m)/sum(sqrt(m)), averaged over scales; the denominator is an experimental soft attention normalization. Raw interaction mass is separately accumulated with reference-height and scale normalization.

Local residual = sum over pixels of ||sum P_ij (n_i+n_j)|| divided by twice total raw interaction mass, with the same scale normalization. Opposing directions cancel locally; opposing residuals in different regions do not cancel. Report the normalized mass distribution over top, middle and bottom, including outside-band tails, plus the eight-direction histogram.

Fit searches discrete horizontal translations and minimizes absolute log ratio to reference interaction + 0.15 * residual + 0.05 * L1 vertical profile difference + soft clearance penalty + movement_weight * abs(shift) / reference band height. The movement weight is 0 in this prototype; the Glyphs test build defaults to 2.0 (see staged-search.md for the exact objective and search). Default minimum approximate raster clearance is 1 pixel. The reference is measured, not hardcoded. Isotropic ablation uses circular unmasked kernels and unit interaction weights. A comparison must calibrate both models separately. This prototype made no font changes.

## Reproduce

From repository root, install research dependencies in a dedicated Python environment:
    python -m pip install -r requirements-research.txt
    python -m unittest discover -s tests -v

Six synthetic tests passed locally on Python with NumPy 2.3.5 and SciPy 1.17.0, including mirror invariance, reference recovery, clearance and orientation/vertical sensitivity. They do not establish perceptual validity.

Exploratory Lato Medium smoke test: Pillow binary raster at 64 px, reference HH at unkerned placement, common band rows 22:68, sigmas 4 and 8, candidates -14 to +8 px. Results (correction in raster pixels, not font units): AV -4, To -10, HO -3, LT -13, VA -4, nn +2, oo +1. LT did not reach target (0.754 versus HH 0.998). These are not comparisons against designer kerning.

## Limits and next research

The integral of raw overlapping fields is non-monotonic near contact: tiny gaps have little white area. Soft normalization improves some intervals but does not guarantee monotonicity. Therefore discrete search and clearance constraints are used. Current clearance is a raster approximation; no subpixel refinement. Field propagation ignores occlusion and can reach counters or unrelated white regions. The reference HH is inappropriate as a universal target without testing case, weight, optical size and punctuation. Vertical profile equality is a soft hypothesis and can be disabled. Scale, reference, balance weights, and clearance are not fitted. At this stage there was no complete word model, Glyphs integration, kerning group output or font mutation; only the Glyphs preview on a separate font copy has been added since.

Next: benchmark against manual kerning on held-out families, separate case and optical size, run isotropic and directional ablations (also residual/profile weights set to zero), compare against a simple gap baseline and published implementations where licenses permit, and run blinded pair/word judgments. Retain the directional terms only if they improve predictions. Investigate visibility-aware propagation and sequence-level balance only after this comparison.
