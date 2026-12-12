# Charot working-master blind test

Status: prepared 12 December 2026; first minimal-correction pass recorded in [the result](charot-workflow-blind-first-pass.md). This is a practical test of how much manual work two fixed starting points need on the master's real contours. It does not validate field direction or generalize to other typefaces. The production kernel and `main` are unchanged.

## Frozen setup

- Source: private `authored/Charot/Charot-Regular_07-12-26 DS.glyphs`, SHA-256 `287da12037ea1cf1f08a79fd999b2b92c626b090c3065e804b071492f9e78334`. The same file is present at the author's Yandex Disk path. One Regular master, 1,382 glyphs, empty LTR/RTL/vertical kerning. It is never edited by the experiment.
- Source outlines and advances were exported to a zero-kerning OTF for reproducible raster calculations. In-memory export disabled the source's feature classes because several class definitions reference absent glyphs and prevent export. The two editable `.glyphs` copies retain the original features. The proof contains ordinary Latin/Cyrillic characters without substitutions; source metrics and outlines are the same in both arms.
- Fixed text: four lines, 52 distinct adjacent pairs, stored privately as `proof.txt` in the experiment directory. Both copies contain precisely the same text tab.
- Arm 1: the current `WhiteSpacePairModel` with movement weight 2, at **89% Strength**, the designer's previously reported working Charot setting.
- Arm 2: E25 directional-field gate **37.5** per 1000 em, followed by mean-gap value at **38% Strength**. This hybrid's field determines only whether to apply a value; the gap rule determines its sign and magnitude.
- Both arms use the same zero-kerning export, 80 px field raster, current clearance/search bounds and integer font-unit rounding. Only nonzero values are written, as direct pair entries for the 52 proof pairs. This is a limited working-text test, not whole-font class kerning.
- A/B mapping was randomized and stored only in the private `optikern-charot-blind-e25-key.json`, outside the review directory. Never disclose it before both copies are saved and the user's preference is recorded.

## Work in Glyphs

The editable files are `working/Charot Test A.glyphs` and `working/Charot Test B.glyphs` in `../OptiKern-research-data/optikern-charot-blind-e25`. They have been opened in Glyphs with the same text. Immutable starting copies are in `initial/`.

1. Start with **A**. Review the four lines in the edit tab and make the kerning corrections you would actually keep. Leave a pair unchanged if it looks right. Save the file. Note the minutes spent, starting with the first correction and ending when satisfied.
2. Then do the same in **B** without opening the private key or consulting the other copy. Save and note the minutes spent.
3. Before unblinding, record which copy required less work and which reads better, or report a tie. Give the two times to the assistant. The assistant will count distinct proof pairs whose effective kerning changed and the sum of absolute changes from the frozen starting values.

Do not change outlines or spacing while performing this comparison. A new group value or exception is allowed. The scorer measures edits on the 52 proof pairs and separately inventories the group effects outside the proof; it does not visually validate those additional pairs. The working copies can be edited; `initial/` and the original source are never overwritten.

## Interpretation

The primary practical evidence is the designer's blind judgment and elapsed editing time. Changed distinct pairs and summed absolute deltas are secondary: a pair adjusted several times still appears once in the saved result, and a class change can affect several pairs at once. One person, one style, one text, and A-before-B order leave learning and text-selection effects. A clear win would justify testing an experimental preview mode; a tie or unclear result closes the E25 product lead for now. It does not justify replacing the installed kernel automatically.

## Reproduction and safeguards

The export, text, pair values, starting copies, and private key have SHA-256 entries in `../OptiKern-research-data/SHA256-MANIFEST.json`. The public calculation and Glyphs scripts are [`charot_blind_pairs.py`](../../experiments/charot_blind_pairs.py), [`prepare_charot_blind.py`](../../glyphs_scripts/prepare_charot_blind.py), and [`score_charot_blind.py`](../../glyphs_scripts/score_charot_blind.py). The starting `.glyphs` copies were reopened through Glyphs MCP: both have 1,382 glyphs, and all 52 effective pair values matched their frozen assignments. The scorer was run on untouched working copies and reported zero changes for both.
