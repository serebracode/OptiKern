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

The designer's observation is right: the instrument need not invent a new
general geometric law for every font. It can keep a deterministic field
engine and use a small number of expert pairs to identify a *font-specific*
mapping from geometric evidence to preferred distance. This is different
from fitting one global Strength slider. The manually adjusted AV/VA and
AT/TA pairs require corrections in opposite directions, so a scalar multiplier
cannot represent both. E10's two global shape coefficients also failed in a
family-held-out study. A richer but bounded comparison model needs empirical
testing; Kern On's success does not prove that our present field descriptors
contain enough information.

## Proposed OptiKern experiment, before any UI or kernel rewrite

1. Keep contours, safety constraints, metrics, and current field prediction.
   Treat expert examples `(pair, accepted kerning)` as calibration constraints.
   Derive geometry descriptors without glyph-name or script labels as model
   features. Include the current field optimum, side profiles, distance and
   orientation summaries, and spacing context.
2. Compare a zero-correction baseline, a low-dimensional regularized target
   correction, and a local comparison model. The correction must be zero at
   identical reference evidence and bounded away from observed examples.
   Report when similar descriptors demand incompatible expert values; do not
   silently average contradictions.
3. Use per-font, per-master splits: choose a fixed initial set of zero and
   nonzero model pairs, hide other authored pair values during calibration,
   then score only held-out pairs. Repeat with model counts 10, 20, 40 and an
   uncertainty/frequency-driven next-pair policy. Keep whole font families
   separate for *external* validation of the calibration procedure.
4. Evaluate prediction before any class compression. Only after the raw model
   improves should a bounded, separate class/exception stage be studied.
   Report worst pair distortion, not only GPOS size.
5. Invite designer judgments in words and paragraphs once offline evidence
   warrants a native trial. Author kerning is an empirical proxy, not a
   perceptual ground truth.

No production behavior changes until this protocol yields an improvement on
previously unseen families and a Glyphs visual review. The previous OFL eight
and frozen 46 are development data after being inspected; new families must be
reserved before their author values are read.
