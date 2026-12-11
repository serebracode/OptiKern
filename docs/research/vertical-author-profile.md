# D06: rowwise field profile at author and model placements

Status: descriptive diagnostic; no candidate correction and no product change.
This follows the rejected [E19 scalar contact target](contact-target-ablation.md)
and checks whether a vertical interaction profile alone explains the AV/AT
placement mismatch.

On private native 8× Glyphs captures, integrate the existing field interaction
over each row of the common body band. Normalize row masses to sum to one.
Record the vertical centroid (0=top, 1=bottom), fraction in the upper half,
and fraction of all field interaction inside the body band. Compare AV and AT
at the authored kern and at the existing model's 89% kern. Positions are
rounded to the nearest 80 px/em raster shift. The 38 proportional OFL styles
and nine Founder/Startup/Taler masters were already inspected in prior work;
this is development evidence, not an independent trial.

| Cohort / placement | AT centroid above AV | Median AT−AV centroid | Median AT−AV upper-half mass | Median AT−AV body fraction |
|---|---:|---:|---:|---:|
| Native OFL 38, author | 37/38 | −.0204 | +.0396 | −.0166 |
| Native OFL 38, model 89% | 37/38 | −.0210 | +.0429 | −.0153 |
| Authored nine, author | 8/9 | −.0218 | +.0400 | −.0195 |
| Authored nine, model 89% | 9/9 | −.0229 | +.0479 | −.0152 |

Within the 38 OFL styles, switching a pair from its authored kern to the
model's kern changes centroid by a median +.0001 for AV and .0000 for AT;
the maximum absolute change is .0035 and .0056 respectively. Even where
pair spacing differs materially, the normalized row profile hardly changes.
AT's top-heavy interaction is therefore a stable *shape descriptor*, but
these measurements alone do not identify the desired distance or justify
another vertical-profile coefficient. The existing model already has a
three-band profile penalty; this audit does not establish an improvement
over it.

The next mathematical candidate should condition the **target interaction**
on shape and font-wide spacing, then prove a signed placement improvement
on families not used to invent the rule. Matching a normalized vertical
profile by itself is unlikely to repair the AV/AT error in this sample.

[Derived per-style measurements](vertical-author-profile.json) and
[reproduction script](../../experiments/vertical_author_profile.py). Source
masks remain outside Git. Run after the external SHA-256 manifest check:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.vertical_author_profile \
  --font-dir ../OptiKern-research-data/optikern-corpus46 \
  --data-dir ../OptiKern-research-data \
  --output docs/research/vertical-author-profile.json
```
