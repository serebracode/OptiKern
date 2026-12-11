# E19: target energy scaled by near-contact extent

Status: research-only partial result; **rejected as a general kerning rule**.
The production kernel, Glyphs plug-in and `main` are unchanged.

## Hypothesis and method

The [AV/AT author geometry diagnostic](av-at-author-geometry.md) found lower
field energy for author-spaced AT than AV in every measured style. A shared
HH target therefore tends to close an open wedge excessively. To test a
glyph-name-independent correction, calculate the near-minimum contour extent
`C` at the unkerned placement for each pair and its HH or nn reference:

`target_energy = reference_energy × (C_pair / C_reference)^0.1`

The exponent 0.1 is **exploratory** and was chosen after inspecting the AV/AT
development evidence. It is not a psychophysical constant. `C` is the mean
count of both raster boundaries within two pixels of the pair's minimum
Euclidean clearance, divided by body-band height. The measure includes some
non-facing outline fragments. The existing field objective and safe-placement
checks then fit this changed target. Strength is 89%; final values are rounded
to integer font units and normalized to 1000 UPM for scoring.

All 46 frozen styles and nine source masters use private 8× coverage masks
captured in Glyphs. Eight other hash-pinned OFL instances use the compiled
binary renderer. The latter fonts have been inspected earlier and are **not
fresh independent validation** for E19. The original 244-pair compiled
inventory lacked AT and TA; this experiment adds those 16 observations in a
separate diagnostic. Author kerning is an empirical comparison, not an
absolute perceptual optimum. External private inputs passed the SHA-256
manifest check (217 files).

| Cohort | Pairs | Existing MAE | E19 MAE | Recorded-nonzero existing → E19 | Families better / worse |
|---|---:|---:|---:|---:|---:|
| Native OFL 46, selected eight pairs | 304 | 16.25 | 15.80 | 24.34 → 23.32 | 13 / 7 |
| Native Founder, Startup, Taler | 63 | 24.98 | 21.87 | 31.12 → 26.76 | 3 / 0 |
| Compiled OFL eight, original inventory | 244 | 13.30 | 13.20 | **24.99 → 26.16** | 2 / 2 |
| Same eight, newly added AT and TA | 16 | 18.81 | 14.50 | 18.81 → 14.50 | 3 / 1 |

Errors are font units per 1000 em; the values written to a font remain
integers. On the native 46, AT improves 29.04 → 26.61, while AV worsens
27.96 → 28.44 and OH worsens 3.64 → 4.93. On the eight compiled styles,
AT improves 20.00 → 14.38 and TA 17.62 → 14.62, but Alegreya's AT/TA
family average worsens by 8.25. In the original eight-style inventory,
Ta worsens 23.88 → 34.12 and To 35.75 → 47.12. The small overall compiled
improvement is driven partly by recorded-zero pairs; it does not establish
better kerning where authors supplied corrections.

## Decision

Do not integrate E19. Contact extent captures a real AV/AT shape difference,
but a single scalar factor transfers poorly to other contour combinations.
The next candidate needs a richer, font-conditioned description of the
*spatial distribution* of interaction and a reserved family-level evaluation.
It should be compared both with authored values and blinded text specimens;
the current author tables alone cannot certify visual quality. No pair-name
exceptions or class presets are inferred from this result.

[Aggregate numbers](contact-target-ablation.json) and
[reproduction script](../../experiments/contact_target_benchmark.py). Run from
the persistent repository after verifying the external data manifest:

```sh
python3 scripts/verify_research_data.py --data-dir ../OptiKern-research-data
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.contact_target_benchmark \
  --font-dir ../OptiKern-research-data/optikern-corpus46 \
  --data-dir ../OptiKern-research-data \
  --output docs/research/contact-target-ablation.json
```
