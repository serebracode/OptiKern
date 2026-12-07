# Compact Glyphs panel

The control surface remains a Vanilla floating panel backed by AppKit, using
native system controls, fonts and semantic colors. It follows the application's
appearance rather than painting a custom light or dark interface. Glyphs can
keep its editing canvas light while the application chrome follows system dark
appearance, so the panel does not infer a theme from the canvas color.

A one-master font has a 380 × 218 point idle panel. The master selector is shown
only for multi-master files, adding one 32-point row. There is no scope selector,
fragment field, proof-text editor, refresh button or permanently empty results
pane. The actions are Calculate and Apply, Strength, and No kerning/Model.
Cancel temporarily replaces Calculate. Calculation expands the panel by 62
points for progress, phase and elapsed time, then collapses it after completion.
The report stays on disk for debugging; the panel shows a short outcome.

The floating level keeps controls available while the user types in native Edit
View. It is not a permanent palette or an always-on-top window across other
applications. The present delivery is still a Script-menu command; this change
is not a newly packaged .glyphsPlugin bundle.

References: [Glyphs plug-in UI](https://glyphsapp.com/learn/plugins),
[Glyphs appearance](https://www.handbook.glyphsapp.com/settings/appearance/),
[Vanilla FloatingWindow](https://vanilla.robotools.dev/en/latest/objects/FloatingWindow.html).
