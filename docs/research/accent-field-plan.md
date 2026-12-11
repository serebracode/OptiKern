# E23 plan: upper-mark field ablation

This diagnostic is informed by E21 and is therefore **development-set
research**, not an independent trial. Compare the unchanged full-outline
field result with a variant where the accented glyph's ink strictly above
the corresponding base glyph's top is removed from the *field calculation*.
The paired base glyph and the 24 accented variants are exactly those in E21.
The unchanged full outline must still pass OptiKern's normal safe-placement
check at the proposed displacement; otherwise retain the full-field result.

Keep the same 80 px/em raster, HH reference, movement weight 2, Strength 89%,
and integer font-unit output. Measure absolute author error and the error in
the accent-versus-base kern change separately for uppercase and lowercase
base pairs, including a subset where both author values are nonzero. Record
how often the full-outline safety check rejects a field-only trim.

This experiment uses known base/accent pairs to isolate a mechanism; such
pairs are **not** an acceptable required input for the eventual whole-font
model. A transferable algorithm must infer relevant body/mark regions from
geometry or existing component structure and still admit real exceptions.
If the trimmed arm wins only on uppercase pairs while regressing `To/Ta`, it
cannot be integrated as a universal accent rule. Eight additional OFL styles
retain unseen accent author values for a later locked candidate test.
