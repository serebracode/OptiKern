# Mathematical model research protocol

Status: research only. Branch `research/mathematical-model`. No production
kernel changes belong here until an alternative passes the gates below.

## What the proposed plan gets right

- Separate hypotheses, experimental implementations and the Glyphs product.
- Preserve a zero-input automatic path: no mandatory expert model pairs.
  Optical fields and measured font geometry remain the principal evidence.
- Compare against the frozen baseline, author kerning and independent visual
  judgments. Author kerning is an empirical reference, not ground truth.
- Keep full font/style context, physical left/right classes, geometric safety,
  runtime and memory in the same evaluation.
- Hold out entire font families, including all their masters and related cuts.
- Avoid a full glyph-by-glyph interaction matrix when sparse witnesses suffice.

## Current mathematical audit

The baseline computes orientation-weighted Gaussian interaction fields from
binary whole-glyph silhouettes. The measured scalar is a mean over scales of
`sum(m)/sum(sqrt(m))`, then a target matching loss plus profile, clearance and
movement terms. HH/nn supply the reference energy. These are engineering
choices; no cited perceptual study derives their exact combination or weights.
The 80-pixel search has been supplemented by experimental area coverage and
local unit refinement, but that improves numerical consistency, not the
perceptual objective. In Charot, stable AV/VA/AT/TA values still disagree with
the designer's preferred balance. Existing classes use facing-side geometry
or inherited Glyphs group seeds and one representative estimate; full outline
guards prevent some unsafe inheritance but do not bound optical error.

## Research sequence

1. Establish a frozen baseline protocol: source hashes, license/provenance,
   eligible scripts, font family, master, pairs, timing, memory, prediction and
   author value. Preserve existing 46-font results as **development** evidence.
2. Audit and compare published methods, equations, assumptions and code
   licenses. Reimplement ideas independently unless a license permits copying.
3. Preregister a small set of deterministic objectives: current field loss;
   normalized exterior negative-space/cavity term; distance-field potential;
   and a font-conditioned rhythm term. Define units, zero anchors, safe domain
   and normalization before fitting weights. Compare nested ablations to detect
   duplicate geometry signals.
4. Fit coefficients using family-held-out folds, never splitting related
   masters across train/test. Report per-family medians, tails, regressions,
   collision count and cost, not only pooled mean author error.
5. Reserve newly sourced OFL families, including Cyrillic and multiple styles,
   before inspecting their pair values. Validate Latin and Cyrillic separately.
   Fonts with no trustworthy kerning remain geometry/performance diagnostics.
6. For class research, use sparse representative neighbors as interaction
   witnesses. Compare member values with their class value at all sampled
   masters; record the largest error and add an exception or split only when
   a preregistered bound fails. Keep the witness budget subquadratic.
7. Test shortlisted models in Glyphs on detached font copies, words and
   paragraphs across sizes. Record the designer's decisions separately from
   author-table error. Integrate only after a repeatable advantage and a full
   product regression check.

## Candidate acceptance gate

An alternative must improve the preregistered family-balanced primary metric
on independent fonts, without a material worsening in worst-family errors,
unsafe placements or unusable runtime. Evidence must include visual review.
No coefficient, class split threshold or glyph-specific exception may be
chosen after seeing the held-out results. If a candidate fails, keep its data
and rejection reason in the research register; leave `main` unchanged.

## Initial source check

- [ElectricBubble](https://github.com/skosch/electricbubble): code repository
  exists; license and exact reusable components still require inspection.
- [YinYangFit](https://skosch.github.io/YinYangFit/): explicitly provisional
  research with models and cost functions; site content is not a code license.
- [Kernall](https://github.com/n8willis/kernall): research repository exists;
  license and implemented algorithms still require inspection.
- [Learning to Kern](https://arxiv.org/abs/2402.14313): set-wise learned
  estimation motivates shared font context, but its neural architecture is
  outside the intended deterministic inference kernel. Paper access is not a
  blanket license to reuse code or data.

Do not import external code until its repository license has been verified.

## First method comparison (10 December 2026)

- ElectricBubble's [author page](https://skosch.github.io/electricbubble/)
  says the project was superseded by YinYangFit. Its attention-normalized
  interaction is close to the normalization already used in OptiKern. The
  useful experiment is whether its attention-region definition improves the
  current model, rather than adopting the whole framework by name.
- [YinYangFit](https://skosch.github.io/YinYangFit/) presents provisional
  cost-function building blocks, including distance transforms and
  orientation/scale responses. Compare one specified deterministic operator
  at a time; the author explicitly treats the work as incomplete.
- [Learning to Kern v2](https://arxiv.org/html/2402.14313v2) reports strong
  results for its set-wise neural model on its own dataset. The transferable
  testable concept is font-wide context. Its reported pixel error cannot be
  compared numerically with OptiKern's font-unit author error without matching
  pair definitions, scaling, data splits and evaluation protocol.
- [Kernall](https://github.com/n8willis/kernall) is a source to inspect; no
  validated equation or code license has yet been extracted from it.

The next experiment must implement the shortlisted operator independently in
the research branch, run it against the frozen baseline, and keep the result
only if it survives family-held-out evaluation. A method working on its own
examples is motivation for replication, not evidence that it works in Glyphs.
