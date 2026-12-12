# Charot working-master blind test: first correction pass

Status: recorded 12 December 2026. The designer said they made **minimal corrective kerning** in both copies. The answer to the blinded preference question was **A**. Elapsed editing times were requested but not supplied, so this report does not claim a measured time saving. The [frozen protocol](charot-workflow-blind-test.md) was fixed before editing.

## Result before unblinding

| Anonymous copy | Distinct proof pairs changed | Sum of absolute changes, font units | Designer's choice |
|---|---:|---:|---|
| A | **15 of 52** | **412** | **A** |
| B | 19 of 52 | 471 | — |

The saved files were compared in Glyphs with their immutable starting copies, using effective pair values. No proof glyph outline, width, component transform, or kerning-group assignment changed. A had initially remained only in the open document and an autosave; it was saved to its named working file before scoring. The exact two-file first-pass snapshot and scored changes are preserved in the private research-data directory under `optikern-charot-blind-e25/reviewed-first-pass`, with SHA-256 entries in its manifest. The original source hash remained `287da12037ea1cf1f08a79fd999b2b92c626b090c3065e804b071492f9e78334`.

## Unblinding and interpretation

**A was the E25 hybrid** (field gate 37.5, mean-gap value at 38%); **B was the current core at 89%**, the designer's previously reported working Charot setting. On this first pass, the hybrid was the designer's choice and needed four fewer distinct pair corrections. The sum of final absolute changes was 59 font units lower. This is a small practical lead on the selected proof text, not a validated general improvement.

The manually corrected copies still disagree on **25 of the 52** pairs. They converge exactly on `AV` at −88, and almost on Cyrillic `ГА` at −130/−129, but differ on `AT` (−79/−94), `TA` (−85/−116) and `To` (−107/−125). The first pass therefore does not establish one common final target for all pairs. The hybrid started too open on some pairs, while the core started too tight on others: `AV` began at −48/−78 and ended at −88 in both; `ГА` began at −90/−189 and ended at −130/−129. This explains why a single Strength change is unlikely to remove every discrepancy, but it does not identify a new mathematical law.

One designer, one master, one 52-pair text, A-before-B editing order, unequal frozen Strength values, and missing time data limit the inference. The count is of *distinct effective pair values that differ in the saved file*, not clicks or correction attempts. The user's wording was “minimal corrective kerning,” so the final copies are a first-pass judgment rather than declared finished fonts. A wider trial or repeated work on a fresh text would be needed before making the hybrid a product option. Nothing from this result enters the production kernel, `main`, or the installed Glyphs instrument.
