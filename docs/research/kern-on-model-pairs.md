# Kern On: model-pair workflow and implications for OptiKern

Inspected on 10 December 2026. The user's Glyphs 3 installation contains
`KernOnGlyphs3.glyphsPlugin`, version 1.37, bundle `com.RMX.Kern-On`, by Tim
Ahrens. Its packaged text resources include `default_groups.txt` and
`pair_frequencies.txt`; the latter has 788,570 lines and script-specific
sections, including Latin, Cyrillic, Armenian and others. We read only the
public text resources and metadata, not the compiled engine. No user font was
changed or passed to Kern On during this audit.

## Documented observable behavior

- [Official manual](https://kern-on.com/manual/): from scratch, the designer
  supplies initial zero-kerning model pairs. Existing kerning can alternatively
  seed models. The manual says roughly 30–100 models per font/master are usual;
  ten pairs are only the starting condition, not a sufficient universal set.
- Models may be zero, negative or positive. Editing an automatic pair promotes
  it to a model. Independent pairs keep manually chosen values without
  influencing the predictive mechanism. Contradictory models are flagged or
  moved out of the model set; the UI exposes which models constrain a pair and
  where the prediction remains under-defined.
- Suggestions emphasize uncertain and influential pairs. A packaged pair
  frequency resource and OpenType feature analysis identify relevant pairs;
  the mechanism does not blindly enumerate every glyph combination.
- During live work, prediction is glyph-pair based and generated on demand.
  Final classes and exceptions are a separate, potentially lossy compression
  of these raw predictions, controlled by an output-size budget. This is
  explicitly stated by the developer in the [manual](https://kern-on.com/manual/)
  and [forum explanation](https://typedrawers.com/discussion/4084/kern-on-semi-automated-kerning-plugin-for-glyphs).
- The algorithmic formula and its parameters are not published in the manual.
  The installed binary establishes version and UI resources, not internal
  mathematics. The product is commercial; no code was copied.

## What this changes in our research question

**Product decision after designer correction:** OptiKern must work from an
unkerned font without asking for ten or any other number of hand-set model
pairs. Its primary evidence is the optical fields and the font's geometry and
spacing. Kern On demonstrates a useful interactive strategy, but its required
manual starting models are not an OptiKern requirement. Expert pair edits may
be an optional later refinement or validation signal, never a precondition for
Calculate or Apply. An optional mode cannot replace a capable automatic mode.

This also changes the research sequence. First determine whether the field
representation can rank plausible distances and support font-wide rhythm
without any author pair values at inference. The existing scalar target and
one Strength multiplier cannot express every shape relationship; E10's two
global shape coefficients failed to generalize. The answer is a better
field-based objective or normalization, not merely asking the designer to
supply more labels. Kern On's internal formula is unpublished, so its success
does not validate our current field descriptors.

## Proposed OptiKern experiment, before any UI or kernel rewrite

1. Keep complete contours, multiscale optical fields and geometric safety.
   Audit how the field score varies with distance for different shapes;
   inspect whether its minima and relative rankings agree with visual rhythm.
2. Derive font-wide reference statistics automatically from repeated side
   geometry and spacing. Do not treat an unrecorded kerning pair or HH at zero
   as an expert-approved anchor. Define uncertainty and reject unstable
   reference candidates rather than requiring designer input.
3. Compare deterministic, unsupervised objectives and normalizations using
   the same untouched metrics. Candidate features may include field overlap,
   scale/orientation balance and negative-space context; no glyph-name rules
   or manually supplied pair values enter inference.
4. Score raw pair predictions before any class compression. Preserve selected
   font families for independent validation, then inspect text in Glyphs.
   Use authored kerning only as an external comparison, not input to the
   automatic method.
5. If useful, study optional expert corrections separately. Measure how they
   affect other pairs and surface contradictions, but keep the zero-input
   automatic path and its quality gate intact.

No production behavior changes until this protocol yields an improvement on
previously unseen families and a Glyphs visual review. The previous OFL eight
and frozen 46 are development data after being inspected; new families must be
reserved before their author values are read.
