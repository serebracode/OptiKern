# Optical strength and cross-family benchmark (2026-12-05)

Linear blend: output = baseline + strength/100 * (absolute model kerning - baseline). Zero preserves baseline, 100 returns model. Baseline defaults to zero for new kerning. Worker accepts explicit baseline per pair; the current Glyphs adapter only offers zero baseline, not existing group/glyph kerning resolution. The modal slider is 0–100 in 5% steps, default 35%. Preview is read-only. Report includes raw and scaled values, baseline, strength and a conservative check of the two neighboring integer raster placements. This is not exact outline collision checking. Raw energy, clearance and objective refer to the unscaled model optimum. Glyphs adapter not executed on macOS in this environment.

Same benchmark protocol as PT Sans: 80 px/em, reference HH/nn, 12.5 units per raw search step, native RAQM effective kerning per 1000 em. Scaling is post-processing, not optimization regularization. Exclude HH, nn, НН. 151 observations across five families, 75 Cyrillic. Versions and SHA-256 of exact tested files:
- PT Sans Regular 2.005: 3bbff9ab698453a4c705ec9ab9d8f528d21562a684bb6816f157163637eac914
- IBM Plex Sans 3.1: dd58324f8a1964b311908e70815323d7fc89f2ef00c24002eb3ef6099258ed4f (locally installed Gradio WOFF2 decompressed with fontTools, 826 cmap entries; includes Cyrillic)
- Spectral Regular 2.001: 0f14ec5be8cbe662a450900546974f425c5b1879d8f9994c8a46f91eea111c78 (TeX Live)
- Inter Regular 4.001 git-9221beed3: d4f2b9e148059a15f014cb0f0b8fea8cd11bfa447dd483bedf1b0adc0e2ba799
- Noto Serif Regular 2.004: 9d7583b7dc9e812afd32a14280c5cac3160012efe50c8d08938f4fea266ff67f
Sources: https://github.com/IBM/plex and https://github.com/googlefonts/spectral. Local files, not asserted to be latest upstream; no binaries committed.

MAE per 1000 em, directional at 0/25/35/50/75/100:
PT Sans (29): 26.48/24.22/23.31/23.46/28.87/40.84; optimal on sample 42%.
IBM Plex (31): 20.32/13.77/12.71/15.31/28.82/44.60; 32%.
Spectral (29): 15.34/13.25/13.47/16.16/23.94/35.78; 29%.
Inter (31): 20.68/18.97/18.76/26.21/44.45/65.17; 31%.
Noto Serif (31): 16.45/15.54/15.50/17.22/24.13/32.98; 30%.
Pooled directional: 19.83/17.11/16.71/19.67/30.14/44.02; best 31% MAE 16.65.
Pooled isotropic: 19.83/16.45/15.37/16.86/26.91/40.09; best 36% MAE 15.34.
Leave-one-family-out: tune integer strength 0–100 by pooled MAE on four families, test remaining family; aggregate directional MAE 16.66 (selected 31–32%), isotropic 15.55 (36–40%). Same selected pair inventory across families; not independent validation of unseen pair geometries. Spectral directional beats isotropic at its respective optimum (13.08 vs 14.91); other four do not. Existing isotropic comparison also removes balance/profile penalties, so not an isolated orientation ablation.

Three blend unit tests ran successfully locally. No new full-suite run or macOS integration test. Small curated sample, native kern not perceptual truth, raw model still fails some pairs (e.g. Inter ДЛ sign). Strength mitigates but does not solve geometry or false positives. Complexity descriptors still not part of solver. Next: matched ablation, separate cap/lower/mixed references, finer resolution, safe minimal-correction regularization, and designer visual feedback.
