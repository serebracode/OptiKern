# Native Glyphs validation

Validated on 2026-12-07 in Glyphs 3.5 through Glyphs MCP 1.11.0,
using PT Sans from the frozen 46-font corpus, imported as a separate test
document. No font files were saved.

- The native Vanilla window opens and resolves the Regular master.
- The external worker completes all 12 default pairs at strength 35;
  every scaled raster check passes and completion displays 100%.
- Model preview writes kerning to a separate font copy and opens a test tab.
- Original restores that copy's complete kerning representation exactly.
- The imported source's kerning representation remains unchanged.
- Immediate cancellation before preparation finishes clears the active job;
  subsequent callbacks do not publish a result.

Native testing exposed an incorrect attempt to activate `kern` through
`tab.features`: imported fonts need not contain that feature entry. The preview
now enables native Edit view kerning with
`tab.graphicView().setDoKerning_(True)`. Its enabled state was read back in
Glyphs; model and restore were repeated successfully without the feature warning.

This checks the master workflow on one native font. It does not establish
visual quality across the corpus or validate instance interpolation. The
existing 46-font numerical results remain separate evidence; the solver did
not change in this fix.
