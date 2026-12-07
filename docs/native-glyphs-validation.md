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

## Whole-font control surface and Apply

The new entry point is `OptiKern_scope.py`. Its compact native panel measures
380 × 218 points at rest for one master and expands to 380 × 280 during work.
No script/fragment selectors or proof-text field remain. Multi-master files
add a selector row. Native content was rendered and inspected; comparison uses
a system segmented control and semantic AppKit appearance.

Native end-to-end testing used a disposable copy with 15 exporting glyphs,
including accented letters, figures, punctuation and a symbol. An artificial
-777 A/V record was inserted into that copy before calculation. The worker
computed 12 × 12 classes; the zero comparison had no LTR records, while the
source copy retained -777 until Apply. Strength 35 → 70 reused the same test
tab. Apply to the explicitly identified disposable font succeeded, wrote only
OK_ classes and replaced old kerning. The actual source document retained zero
kerning throughout. The backup saved with makeCopy did not change the test
source's filepath. This is not a claim that the full large-font matrix finished.

The full local inventory preparation was also exercised: 1,382 glyph records,
1,322 usable targets and 60 separately reported exclusions. The class planner
produced about 207,000 representative combinations. A 32-glyph mixed sample
produced 621 class pairs in about 30 seconds with six processes. Whole-font
runtime remains a limitation; no full-matrix timing is claimed from this sample.

The orientation-mixing optimization was separately checked on all 46 frozen
samples: 1,399 predictions, zero changed optima. Class estimates are not exact
solver equivalences; the full-contour exception policy and its explicit-zero
override are covered by regression tests.
