# Compact Glyphs panel

The control surface remains a Vanilla floating panel backed by AppKit, using
native system controls, fonts and semantic colors. It follows the application's
appearance rather than painting a custom light or dark interface. Glyphs can
keep its editing canvas light while the application chrome follows system dark
appearance, so the panel does not infer a theme from the canvas color.

Whole font uses a 380 x 218 point idle panel. Test text is the default mode,
adding a 76-point text-entry area and calculating only unique adjacent pairs
from that sample. Apply is hidden and blocked in Test text; the preview uses
direct glyph pairs without classes. Whole font retains Calculate and Apply.
The master selector appears only for multi-master files, adding 32 points.
Cancel replaces Calculate while busy. Progress appears only during calculation,
adding 62 points, then collapses. Small percentages display a decimal place.
There is no permanently empty results pane. Reports remain on disk.

The floating level keeps controls available while the user types in native Edit
View. It is not a permanent palette or an always-on-top window across other
applications. The present delivery is still a Script-menu command; this change
is not a newly packaged .glyphsPlugin bundle.

References: [Glyphs plug-in UI](https://glyphsapp.com/learn/plugins),
[Glyphs appearance](https://www.handbook.glyphsapp.com/settings/appearance/),
[Vanilla FloatingWindow](https://vanilla.robotools.dev/en/latest/objects/FloatingWindow.html).
