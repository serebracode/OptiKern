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

## Eight-style native check

The same day, PT Sans and PT Serif Regular, Bold, Italic and Bold Italic were
each tested through both the master and static-instance paths: 16 runs.
All completed at 100%, with 10–12 eligible default pairs per run. In every
run, Model changed only the test copy, native kerning was enabled, Original
restored the copy's full kerning representation, and source kerning remained
unchanged. No font files were saved; all documents opened specifically by the
batch were closed. Preexisting documents' kerning also remained unchanged.
See [native results](benchmarks/native-glyphs-eight-styles.json).

The installer now places an independent copy and worker environment in
`~/Library/Application Support/OptiKern/app`. The installed launcher was run
inside Glyphs, completed the 12-pair PT Sans calculation and passed model/restore
again. Missing preparation pairs are now retained in JSON and the visible
report rather than appearing only in the Macro Panel.

The eight compiled fonts each import as a single master. Their static-instance
tests exercise the interpolation API but do not validate blending distinct
source masters. These checks do not establish perceptual quality. The existing
46-font numerical results remain separate evidence; the solver did not change.

## Text proofing and floating controls

The text-proofing UI was validated on a separate local source-font copy:
37 distinct mixed Latin/Cyrillic pairs, automatic preview of the same full text,
then an automatic Strength update from 35 to 70. The output font and tab remained
the same objects. Original restored zero pair records and the original source
also retained zero records. Copying a newly edited test-tab paragraph back into
the panel invalidated the cache and returned to the compact idle state.

Native panel level was 3 (floating); the panel remained visible. Idle height
was 398 with progress and spinner hidden. Calculate revealed both; completion
hid the spinner. Strength updates use the existing raw optimum, not a new fit;
unit tests compare their values and safety flags against fresh searches at
0, 20, 70 and 100 percent, including a non-1000 UPM font.
