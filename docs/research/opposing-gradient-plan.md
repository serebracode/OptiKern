# E13 preregistration: opposing distance gradients

Test one additional attention factor from ElectricBubble's described gradient
geometry. Keep E12's equidistance factor `exp(-4 contrast²)`. For each glyph's
Euclidean distance field, take its unit gradient and define
`opposition = clip((1 - dot(grad_left, grad_right))/2, 0, 1)`.
Multiply interaction by this value in empty cells. Opposing outward normals
get weight one; parallel ones get zero. No glyph names, fitting coefficients,
pair tables or class changes. Use the same 80px grid and movement weight 2.

Run the same frozen 46-font and authored nine-master protocols as E12 at
35/89/100. Compare full per-family error and Charot's four designer pairs.
Do not install based on a pooled mean alone; a useful model must improve the
high-strength comparison without worsening the manual AVA/ATA diagnostic and
must later pass independent family validation. This is not a reproduction of
the complete ElectricBubble method.
