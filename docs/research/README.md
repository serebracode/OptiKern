# Research register — OptiKern

The [font source registry](font-sources.md) links all recovered test fonts,
including the private exact binaries and public upstream files.

The [persistent workspace record](persistent-workspace.md) identifies the
canonical checkout and verifies the external private inputs; `/private/tmp`
is scratch space only.

Updated 2026-12-11. Research is recorded here before a candidate becomes the
production default. A positive result, failed experiment, untested hypothesis
and implementation decision are different evidence classes. Full copyrighted
papers are not vendored: record primary links and our own analysis instead.

The [directed force-equilibrium pilot](force-equilibrium-pilot.md) tests a
separate attraction/repulsion solver and rejects its initial parameterization. The
[first-visible-contact force pilot](visible-contact-force-pilot.md) passes
synthetic length/sampling checks but does not beat the current core on the
three inspected fonts. The [projection-sign diagnostic](projection-sign-diagnostic.md)
finds that reverse rays matter on a synthetic overhang but have negligible
force near the inspected font decisions.

The [fixed-angle orientation ablation](orientation-ablation-pilot.md) uses shared
visible contacts, synthetic density alignment and three newly sourced OFL
families. It finds a small numerical angular-weight effect but no evidence to
replace the current kernel.

The [blinded text pilot](blind-orientation-protocol.md) is complete. Its
[reader result](blind-orientation-result.md) favors the current core over the
force solver; [contact dominance](contact-dominance-diagnostic.md) does not
explain the Lora To failure with one uniquely strong patch.

The [11 December decision](decision-2026-12-11.md) stops the series of local
feature ablations. The next deliverable is a blinded, replayable text-specimen
evaluation in Glyphs, followed by one font-conditioned system-level candidate.
The 46-font corpus is development evidence, not a fresh validation set.

## Sources and their actual scope

| ID | Primary source | Read / established here | Consequence for OptiKern |
|---|---|---|---|
| R01 | [Arnheim, Art and Visual Perception, UC Press](https://www.ucpress.edu/books/art-and-visual-perception-second-edition/epub-pdf) | Publisher record; the complete book has not been critically reread in this audit | Conceptual motivation; no claim that our numerical energy or coefficients are Arnheim's formula |
| R02 | [Hersch, Betrisey, Bur, Gurtler, 1995, Perceptually Tuned Generation of Grayscale Fonts](https://lspwww.epfl.ch/publications/typography/ptgogf_95.pdf) | Character-spacing section, printed pp. 85–88; PDF pp. 8–11, especially transformations on PDF p. 9 | Investigate transformed visible space; test an explicit interpretation rather than just citing the paper |
| R03 | [Nakatsuru, Uchida, 2024, Learning to Kern, v2](https://arxiv.org/html/2402.14313v2) | Sections 1–3, 5–6, published arXiv text | Compare whole-shape and side features; separate font-wide consistency from independent pair estimation |
| R04 | [Willis, Quantifying the assessment of letter spacing, ATypI 2020](https://atypi.org/presentation/quantifying-the-assessment-of-letter-spacing/) | Presentation abstract, not a fully inspected experimental dataset | Design native assessment specimens; does not supply a tested kerning formula |
| R05 | [ElectricBubble, model notes](https://skosch.github.io/electricbubble/) | Inspected the published description of multi-scale filtering, interaction, attention normalization and its stated limits; no implementation imported | Our scalar energy is conceptually related to attention-normalized interaction, but the page does not validate our formula or a universal target; investigate spatial attention and font context |
| R06 | [CounterSpace, GitHub](https://github.com/simoncozens/CounterSpace) | Inspected the project description and Apache-2.0 license; the author calls it an experimental proof of concept and cautions against whole-font automatic kerning | A countershape/negative-space baseline is available for a controlled comparison; no source code has been copied into OptiKern |

R02 transforms visible exterior space, limits cavity contributions, and uses
reference intervals. Our 45-degree envelope and depth operators are research
interpretations, not a complete reproduction of that rasterization system.

R03 learns existing font spacing; its set-wise results and whole-image feature
comparison motivate shared font context. They do not prove that copying author
spacing is perceptually optimal, or that a hand-built pair loss is set-wise.

Existing implementation-policy research is indexed in
[kerning eligibility](../kerning-eligibility.md): Glyphs groups/diacritics,
component inheritance, Kern On fixed-width policies, OpenType kern/dist/vkrn,
and FontForge lookups. These are engineering sources, not perception studies.
The [panel notes](../compact-glyphs-panel.md) separately document native UI.

## Mathematical audit

The full-contour field model remains in `optikern/directional_field.py` and its
numerically equivalent optimized kernel in `optikern/scope_model.py`.
For scale s let m_s(x,y) be interaction density. Its current scalar is

`E = mean_s(sum(m_s) / sum(sqrt(m_s)))`.

This is self-normalized interaction intensity. It is not white-space area,
outline distance, visual energy established by physics, or a validated human
response. Equal E does not imply equal spacing rhythm. Vertical statistics
reduce each interaction to three bands; the objective does not compare the
full spatial map. Its local balance penalty is an engineering choice.

The shared HH/nn target leaves only one kind of reference per case. Research
on different straight/curved border combinations makes a single universal
reference a substantive untested assumption. Existing metrics also encode
style intent; changing the loss cannot identify that intent automatically.

The user-observed AVA/ATA mismatch is therefore a counterexample to sufficiency
of the scalar objective. It does not by itself establish the cause, a correct
AV value, or a universal correction for diagonal glyphs. No tested descriptor
uses glyph names to switch AV on or AT off.

[D03 vertical field profile](vertical-field-profile.md) now measures the
rowwise facing gap and optical interaction on four native font captures. It
is a diagnostic of information discarded by the scalar, not a validated new
objective or a change to the production kernel.

[D04 Strength and contact audit](strength-author-audit.md) compares stored
predictions to author kerning on the frozen 46, independent eight and nine
authored masters, then checks near-contact extent on the native 46 captures.
It finds no validated single Strength setting or nearest-point correction.

[E16 zero-decision ablation](zero-decision-ablation.md) rejects a simple
raw-magnitude threshold: it improves some zero-heavy averages but suppresses
many recorded nonzero pairs and regresses the native 46 subset.

[E17 objective-margin diagnostic](objective-margin-ablation.md) finds that
the existing objective's improvement over zero ranks recorded nonzero pairs
about as well as raw correction magnitude on the 46 native subset and worse
on the authored native masters; no new zero gate is accepted.

[E18 vertical-extent ablation](vertical-extent-ablation.md) rejects one
scalar summary of rowwise interaction: it worsens family-held-out error and
does not separate AV from AT interaction shape.

[D05 AV/AT author geometry](av-at-author-geometry.md) compares final white
gaps and author-placement field energies across 38 native OFL styles, nine
authored masters, eight additional OFL instances and Charot. It finds a
repeatable target-energy mismatch under a single HH reference without adding
glyph-name rules.

[E19 contact-conditioned target](contact-target-ablation.md) tests a universal
near-contact energy factor. It improves AT/TA in several cohorts but worsens
recorded-nonzero pairs in the eight-style compiled set, particularly Ta/To.
The factor is rejected as a general rule; no product kernel change follows.
[D06 vertical author profile](vertical-author-profile.md) shows that AT's
interaction is generally closer to the top of the body than AV's, but the normalized
profile barely changes between authored and model placements. It is not a
standalone spacing target.
[D07 font-relative height audit](vertical-extent-groups.md) measures high,
low, mixed, above-cap and below-baseline pairs in the frozen 46-font inventory.
Its groups are confounded by pair shape, so the matched
[E21 accent protocol](height-accent-plan.md) was fixed before reading new
author values.
[E21 matched accented pairs](height-accent-results.md) finds near-universal
base-kern inheritance for uppercase accents but frequent real `To/Ta`
exceptions; the current model often changes inherited pairs and poorly
predicts lowercase-accent differences. [E22 descender clipping](descender-mask-ablation.md)
shows that below-baseline ink has a much smaller effect on this solver.
[E23 upper-mark field ablation](accent-field-ablation.md) improves inherited
accent values but badly regresses recorded exceptions, even with full-outline
collision safety. [E24 nearest-mark proximity](mark-proximity-diagnostic.md)
cannot separate changed from unchanged kerning within `Ta/To`; a simple
distance gate is rejected. Eight additional OFL styles have uninspected
accent-pair values reserved for the next locked candidate; the families
themselves were used in earlier studies.
The next spatial-field test should compare *where* interaction is concentrated
and use font-wide reference context. The ElectricBubble author explicitly
warns that fitting too many global parameters can yield implausible attention
regions; therefore a higher-dimensional descriptor needs family-held-out
validation and a complexity check, not just better development-set MAE.

## Experiment decisions

| ID | Candidate | Evidence | Decision |
|---|---|---|---|
| E01 | Conditional harmonic-width correction, 75% coverage, IQR gate, local shift bound | [Original report](../white-space-rhythm.md), 46 fonts / 1399 observations | Disabled by default: thresholds are not derived from cited research; high-Strength author error regresses |
| E02 | Visible side space: 45-degree envelope plus global-extremum depth cap | [Raw](perceived-space-global46.json), [family evaluation](perceived-space-global46-evaluation.json) | Rejected: deteriorates pooled comparisons; global cap also conflates diagonal openness with concavities |
| E03 | Visible side space: preserve diagonal slope, cap concavities against a concave majorant | [Raw](perceived-space-hull46.json), [family evaluation](perceived-space-hull46-evaluation.json) | Rejected: better interpretation than E02, but all 20 held-out family folds choose zero additional weight |

Each geometric candidate was measured on the entire hash-pinned 46-font corpus,
using 1399 supported observations. The main proportional non-control comparison
has 1075 observations. Monospaced fonts and Latin-only subsets remain diagnostic
and do not override eligibility rules. No test corpus binaries or user outlines
were added here. The private Charot diagnostic is not training truth.

For weight .25 (the smallest nonzero tested weight), pooled author MAE per
1000 em is:

| Candidate | 35% | 89% | 100% |
|---|---:|---:|---:|
| Original fields, no corridor correction | 17.94 | 20.23 | 22.14 |
| E01, previously installed weight 2 | 17.46 | 21.52 | 24.14 |
| E02 | 20.34 | 21.68 | 22.81 |
| E03 | 18.21 | 22.48 | 25.21 |

All tested nonzero E02/E03 weights worsen pooled MAE at all three strengths.
The family-balanced held-out procedure selects the weight on other families
using mean error across 35/89/100. E02's selected held-out error is 21.82 versus
20.58 baseline; E03 chooses weight zero in every fold, retaining 20.58.
Per-font results include regressions. None of these comparisons independently
measures perceived rhythm. Movement weight 2 was already tuned on this corpus:
these are conditional ablations, not independent validation of the whole model.

## Reproduction

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.perceived_space_benchmark --font-dir /path/to/corpus46 --geometry global --output global.json --workers 4
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m experiments.perceived_space_benchmark --font-dir /path/to/corpus46 --geometry hull --output hull.json --workers 4
.venv/bin/python -m experiments.evaluate_perceived_space global.json --output global-evaluation.json
.venv/bin/python -m experiments.evaluate_perceived_space hull.json --output hull-evaluation.json
```

The candidate score is the original field objective plus
`lambda * min(coverage, reference_coverage) * ((S(dx)-Sref)/max(abs(Sref),1/h))^2`.
Here S is transformed mean gap divided by band height h; horizontal translation
adds dx/h exactly. Depth is .15h; the tested weights are 0, .25, 1, 4, 16.
These are declared hypotheses, not coefficients given by the publications.
Every candidate uses the full registered search grid and original collision
checks. Exhaustive scoring is used; these reports do not claim a new staged
search implementation or a full-font class-matrix validation.

## Outstanding work, not claimed as completed

1. Explicit multi-reference calibration: HH/HO/OH/OO and nn/no/on/oo, with
   user-confirmed zero intervals and separate mixed-case treatment. Do not
   silently assume every pair is correct at zero in every font.
2. A font-wide consistency objective, anchored by those references, retaining
   full-shape evidence. Shared anchors alone are not set-wise optimization.
3. Native blinded comparison in words, triplets and paragraphs, across sizes,
   styles and scripts, with recorded user decisions and independent test fonts.
4. Joint evaluation of Strength and regularization: the historical choice of
   movement weight at 35% does not validate its use at 89–100%.

The current work improves evidence, reproducibility and default behavior by
removing an unsupported conditional correction. It does not resolve AVA/ATA
or establish a universally best perceptual kerning model.

## Output quantization

Only the final font-unit correction after Strength is rounded to an integer,
with exact halves away from zero. Collision/clearance validation uses that
rounded value. Raster metrics and raw optima are unchanged. The tables above
compare unquantized blended predictions, as did their recorded baselines;
they are not a fresh benchmark of applied integer values.

## D01 — user-adjusted Charot diagnostic, 2026-12-07

[Recorded values and provenance](charot-manual-ava-ata.json). Read-only live
inspection found AV=-100, VA=-80, AT=-110, TA=-120 in the test document.
The original document has no records for those four pairs. Compared with the
previously inspected baseline report at 89%, the user closes AV/VA by about
22/13 units and opens AT/TA by about 24/36 units. These are opposite correction
directions: a common positive Strength multiplier cannot recover the example.
This replaces the incomplete diagnosis that only AV/VA needed tightening.

This observation is a single-style expert preference, not a training truth for
all fonts. It is an explicit diagnostic to test new hypotheses. No private
outlines or source paths are stored, and the historical model values are not
mislabelled as a fresh inference run. Raw and integer-output values are kept
distinct in the record. The test document was neither changed nor saved.

## D02 — next manual observations

[Predeclared calibration and held-out pairs](manual-calibration-plan.md).
This distinguishes accepted zero intervals, parameter fitting and subsequent
within-font validation before the additional preference values are collected.
The requested meaning of the 50% slider midpoint is pending clarification.

## D03 / E04–E06 — authored source families, 2026-12-08

[Founder, Startup and Taler: audit and controlled experiments](authored-source-study.md).
Nine master layers, source-group resolution, metrics and source hashes;
reference conditioning, numerical precision, and visible-field ablations.
Both positive and negative results are retained; no new model is deployed.

## E07–E09 / N01 — native precision, 2026-12-08

[Coverage, local unit refinement, sampling review and native UI checks](native-precision.md).
All 46 samples were rendered in Glyphs on an explicit 10-pair protocol;
three-level checks also cover the supplied families and Charot. This isolates
numerical consistency from the unresolved AVA/ATA perception objective.
The binary default is retained; coverage remains opt-in research for Test text.

## E10 — shape-conditioned target

[Predeclared protocol](shape-calibration-plan.md) and
[family-held-out result](shape-target-result.md). The two-feature target
regressed at 89% and was rejected for production.

## E11 — user mathematical proposal

[Original user concept](optikern-mathematical-model-proposal.md) proposes
separate space, field and font-rhythm terms, then left/right class signatures
from pair interactions. Its equations and example matrix are hypotheses, not
measured outputs. The cited external projects require independent review.

The trial choice of a representative near the facing-side median was reverted
from the working solver pending measured quality evidence. It did not
implement interaction-signature clustering or establish perceptual error
bounds. A geometric-only inventory of all 46 frozen open-source fonts at 80px,
depth 8 and one-pixel tolerance yielded millions of representative cells in
many large fonts (Amiri: 25.9 million). Therefore splitting every inherited
group by geometry is rejected as a production strategy. This inventory also
includes out-of-scope glyphs; it diagnoses scaling, not final eligible counts.
A sparse, capped witness protocol must measure worst pair differences across
styles before any further splitting or individual exceptions are justified.

## E25 — geometric floor and the zero/nonzero split

[Seven parameter-free gap rules against the stored field predictions](naive-baseline-floor.md),
with the error to author kerning split by whether the author kerned the pair.
Pooled, the field model beats every rule (17.24 against 19.97 for the best).
The whole margin is on pairs left at zero. On the 411 kerned pairs of the
proportional corpus each model is scored at its own best Strength, and the
mean-gap rule is closer to the author than the production model: 19.18
against 28.25, and 16.16 against 24.85 on the eight instances. A rule is the
most accurate method on 33 of the 35 fonts with kerned pairs. The production
movement penalty lowers the zero-row error from 13.78 to 5.77 at 35% and
raises the kerned-pair error from 30.04 to 37.57. The reversal is not only
missing records: it holds on zero rows the binary does record.

A hybrid that keeps the field model as the decision to kern and takes the
value from the mean gap is family-held-out 15.51 against 16.36, and 11.41
against 13.59 when its numbers chosen on the 46 are transferred to the eight
instances. Repeating the field run at 160px changes many raw values and the
kerned-pair error by half a unit, so raster size does not explain it.

No production change. From here on, zero and kerned rows are reported
separately, and no regularizer, Strength or candidate is selected on the
pooled error. Whether to kern and by how much are treated as two questions.
The author table remains a reference: the result says which model reproduces
recorded kerning, not which one reads better.
