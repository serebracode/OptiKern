# Blinded text pilot: visible-contact orientation

Status: **specimens prepared; no reader preferences collected yet**. Protocol frozen 11 December 2026 after the [fixed-angle ablation](orientation-ablation-pilot.md). No model parameter will be changed after viewing these sheets.

## Questions fixed before rating

1. Does normal-centered angular weighting improve the rhythm of text compared with equal outward-ray weights after density was aligned on synthetic parallel strokes?
2. Does that directed force model improve text compared with the current OptiKern numerical core?

These are two separate paired comparisons. A/B order is randomized independently for each text item with seed `20261211`. The viewer sees only `Study 1` or `Study 2`, font, size, text, and A/B. The [generator](../../experiments/blind_text_specimens.py) saves the answer key separately; neither the review page nor card filenames reveal the A/B mapping.

## Frozen material and rendering

- Exact inputs: [Manrope 400, Alegreya Sans Regular, Lora 400](orientation-newfonts-manifest.json), SHA-checked before use. These families were numerically inspected in the orientation study but have not yet been rated in a blind text comparison.
- Seven fixed texts: `AVATAR`, `ATLAS`, `AVENUE`, `Today`, `TOTAL`, `AVATAR ATLAS AVENUE`, `Today, the AVATAR travels to ATLAS.` They contain 30 unique non-space adjacent pairs and 60 pair occurrences per font across the seven texts.
- Two sizes, 40 and 64 px/em; no automatic line wrapping. The same font outlines, unkerned HarfBuzz advances, glyph order, line breaks and raster engine are used for every alternative. Only integer font-unit pair corrections differ. Ligatures and source-font kerning are disabled during drawing.
- Pair predictions use 80 px/em raster geometry and are scaled to the display sizes. The directed and uniform force arms use the [frozen shared-contact formula](orientation-ablation-pilot.md), including the `+0.25 px` synthetic density offset for uniform. The current-core arm uses the directional PairModel with movement penalty `2` and its saved benchmark objective at full raw strength. This is a fixed research comparator, not a claim that the installed Glyphs panel has identical rendering or UI settings.
- For a force arm's `undefined` pair, substitute the same current-core correction. This makes its output a **hybrid**. Do not remove that pair or sample from the primary comparison. If both rendered alternatives become identical after substitution, flag the item and exclude it from preference counts; no such item occurs in this set.

| Font | Directed undefined unique pairs / 30 | Occurrences / 60 | Uniform undefined unique pairs / 30 | Occurrences / 60 |
|---|---:|---:|---:|---:|
| Manrope | 0 | 0 | 0 | 0 |
| Alegreya Sans | 2 | 4 | 2 | 4 |
| Lora | 4 | 9 | 4 | 9 |

## Evaluation and analysis

Twelve cards cover 3 fonts × 2 sizes × 2 comparisons. Each contains the seven identical texts with independently randomized A/B order, for 84 response slots. The question is **“Which version has fewer disruptive gaps?”**, with `A`, `B`, and `cannot tell` as allowed answers. Keep word and line judgments separate. Report by family and size before any pooled count; repeated texts, two sizes and one evaluator are not independent observations. A preference is not treated as a measured psychophysical threshold.

The primary count includes every non-identical sample, including hybrids. A secondary count uses only texts where **both** force arms define every pair; show its smaller denominator. Report undefined unique pairs and pair occurrences for each font. Ties on non-identical outputs remain “cannot tell”; an identical output is a separate category, not a vote for either model. Use the [scorer](../../experiments/score_blind_text.py) only after responses are saved. The private answer key is intentionally outside the review directory.

The 12 sheets and local review page are preserved in the [private asset repository](https://github.com/serebracode/OptiKern-research-fonts/tree/228dce8aed9d1ba9c129c8d2c7eda6b4ebeb58cf/blind-study/cards) with SHA-256 metadata. A separate [private key directory](https://github.com/serebracode/OptiKern-research-fonts/tree/228dce8aed9d1ba9c129c8d2c7eda6b4ebeb58cf/blind-study/key) must remain unopened until ratings are submitted. The same assets are in the persistent sibling `OptiKern-research-data` archive, whose integrity checker covers all 231 files.

### Reader steps

Open `blind-study/cards/review.html` from the private asset clone, or the local copy in `../OptiKern-research-data/optikern-blind-orientation-20261211/review.html`. Choose A, B or “cannot tell” for each numbered row. Click **Скачать ответы** and provide the resulting `optikern-blind-answers.json`. Do not open the key before exporting responses. The review page does not send results over the network; it stores selections locally in the browser until export.

This is a rasterized Latin pilot, not native Glyphs shaping or a general-script validation. A positive or negative preference here will inform the next research decision, but any changed formula requires newly held-out families.
