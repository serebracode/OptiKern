# Charot working-master blind test: first correction pass

Status: corrected 12 December 2026 after the designer pointed out that the work mixed individual and group kerning. The designer made **minimal corrective kerning** in the four-line text and chose **A** before unblinding. Elapsed editing times were requested but not supplied. The [frozen protocol](charot-workflow-blind-test.md) was fixed before editing.

## Result before unblinding

| Anonymous copy | Distinct pairs changed **in the four-line proof** | Sum of changes **on those pairs**, font units | Designer's choice |
|---|---:|---:|---|
| A | **15 of 52** | **412** | **A** |
| B | 19 of 52 | 471 | — |

The saved files were compared in Glyphs with their immutable starting copies, using effective pair values. **These numbers are not a count of manual actions and do not describe the whole font.** No proof glyph outline, width, component transform, or kerning-group assignment changed. A had initially remained only in the open document and an autosave; it was saved to its named working file before scoring. The exact two-file first-pass snapshot and scored changes are preserved in the private research-data directory under `optikern-charot-blind-e25/reviewed-first-pass`, with SHA-256 entries in its manifest. The original source hash remained `287da12037ea1cf1f08a79fd999b2b92c626b090c3065e804b071492f9e78334`.

## Individual and group records

Both starting copies had only individual entries for their nonzero proof pairs: **13 in A, 19 in B**. They also retained the source's existing `KO_` kerning-group assignments, but had **no group kerning values**. The designer then edited individual pairs and added group-to-group values:

| First-pass saved result | A | B |
|---|---:|---:|
| Changed proof pairs resolved by individual entries | 7 | 11 |
| Changed proof pairs resolved by group entries | 8 | 8 |
| New group-to-group entries in the font | 8 | 6 |
| Exported glyph pairs whose effective value changed through a group entry | 1,762 | 1,997 |
| Of those, pairs **outside the four-line proof** | **1,754** | **1,989** |

The scorer enumerated exported members of each group pair and compared their effective Glyphs kerning values before and after the edit. Every listed group combination changed its effective value. **Only eight of those pairs per arm occur in the proof text.** The 1,754/1,989 others were *affected*, not visually reviewed; contextual shaping and the quality of those inherited values remain untested. Thus the practical result is a **mixed direct/group edit** on a fixed text. The earlier wording that A “needed four fewer pair corrections” was too strong: A had four fewer *distinct proof pairs with changed effective values*, while group entries can alter many pairs at once and may take different effort to create or inspect.

## Unblinding and interpretation

**A was the E25 hybrid** (field gate 37.5, mean-gap value at 38%); **B was the current core at 89%**, the designer's previously reported working Charot setting. On this first pass, the hybrid was the designer's choice; 15 proof pairs changed in A and 19 in B. The sum of effective changes *within the proof* was 59 font units lower in A. This is a limited observation about the chosen text, not evidence that the hybrid needs fewer manual actions or produces better group kerning across Charot.

The manually corrected copies still disagree on **25 of the 52** pairs. They converge exactly on `AV` at −88, and almost on Cyrillic `ГА` at −130/−129, but differ on `AT` (−79/−94), `TA` (−85/−116) and `To` (−107/−125). The first pass therefore does not establish one common final target for all pairs. The hybrid started too open on some pairs, while the core started too tight on others: `AV` began at −48/−78 and ended at −88 in both; `ГА` began at −90/−189 and ended at −130/−129. This explains why a single Strength change is unlikely to remove every discrepancy, but it does not identify a new mathematical law.

One designer, one master, one 52-pair text, A-before-B editing order, unequal frozen Strength values, and missing time data limit the inference. The count is of *distinct effective pair values that differ in the proof*, not clicks or correction attempts. The user's wording was “minimal corrective kerning,” so the final copies are a first-pass judgment rather than declared finished fonts. Before treating either copy as a whole-font result, the inherited effects of its new group entries need separate review outside the proof. Nothing from this result enters the production kernel, `main`, or the installed Glyphs instrument.
