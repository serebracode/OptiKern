# Manual Charot calibration protocol

2026-12-07. Prepared before collecting additional manual values. The previous
AV/VA/AT/TA adjustments are known diagnostics, not held-out observations.
All characters below were checked present in the open Charot test font.
No preview or source font was changed to prepare this protocol.

## Specimen

```text
HHHOHOOO
nnnonooo
AW WA AY YA
To Ta LT LA
ГА АГ ТА АТ
```

Keep the original metrics and advances. Record accepted zero kerning as an
explicit preference, not as missing evidence. The source must not be changed;
use the existing test copy. Do not recalculate it after manual corrections,
since doing so can overwrite those corrections. Preserve the earlier AV/VA/AT/TA
preferences and inspect the new pairs in words and at a second size as well.
The specimen is a measurement protocol, not a universal list of zero pairs.

## Predeclared partition

Calibration references: HH, HO, OH, OO; nn, no, on, oo. Their values must be
read from the user's reviewed font, including explicit acceptance of zero.
No zero assumption is allowed solely from their glyph names.

Additional fitting diagnostics: the already known AV, VA, AT, TA, plus AW,
WA, To, Ta. Held-out pair preferences: AY, YA, LT, LA, ГА, АГ, ТА, АТ.
Read the held-out values only for evaluation, after freezing candidate
parameters; do not keep revising the same candidate against these values while
calling them held-out. This is within-font pair validation, not unseen-family
or human-population validation. Existing 46-font data have already been used
in development; they remain regression evidence, not a fresh independent test.

## Intended model investigation

Shared, user-reviewed reference intervals can calibrate style density while
full-shape and transformed-space descriptors account for pair differences.
Compare straight/round/mixed cases, left-right asymmetry, and uppercase to
lowercase before selecting a formula. Expert observations should constrain
shape-based parameters, not create glyph-name switches or hardcoded AV rules.
The example requires closing AV/VA while opening AT/TA relative to the old
prediction, so a scalar Strength change cannot fit it alone.

A neutral-centered density control and a zero-kerning-centered Strength control
have different meanings. User clarification is pending; do not silently remap
50% or change stored model results before that intent is known.

The theoretical motivation and the failed mathematical candidates are indexed
in [the research register](README.md), especially R02 and R03. This protocol
does not itself establish a perceptual law or choose a new loss coefficient.
