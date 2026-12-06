# Changelog

## Unreleased — audit fixes

- Remove the early class-export prototype (`OptiKern_run.py`) and its placeholder modules. It wrote two all-glyph `OK_*` classes into the open font without optical analysis.
- Name the proportional samples where the regularized model is worse than no kerning and than the isotropic kernel. `experiments.evaluate_corpus` emits both lists and the corpus report gains an isotropic column.
- Keep expected geometry problems as per-pair rows in the worker; any other exception aborts with its traceback.
- Say whether the fixed-pitch refusal comes from the font or from equal advances.
- Document the seven corpus fixtures that have no download URL.
- Add CI for the unit tests and a minimal `ruff` check; ignore font binaries and default experiment outputs.
- Bring setup, instance-strength and field-model notes in line with the current build.
- 57 Python tests pass; Glyphs execution still requires on-device validation.

## 2026-12-06 — Glyphs pair-testing build

- Bring directional-field research, shape descriptors, benchmarks and instance UI into main.
- Add geometry-first side-class planner and parallel compiled-font inventories.
- Add native Model/Original comparison in a separate geometry-snapshot font copy.
- Exclude unsafe and search-boundary pair results; preserve explicit zeros and roll back failed writes.
- Add Glyphs 3 installer and setup/test instructions.
- 28 Python tests passed at that build; actual Glyphs execution remains to be validated locally.

## 2026-12-06 — Frozen 46-sample validation

- Reconstruct and pin all 46 historical sample labels; verify distinct binaries and intended styles.
- Evaluate seven movement weights, historical/matched isotropic baselines and 46 group inventories.
- Select movement weight 2.0 in all 20 held-out design-group folds; use it in the Glyphs test build.
- Cache exact complete-silhouette fields with a 64 MiB buffer budget per process; confirm unchanged predictions on all 46 samples.
- Preserve fixed-pitch advances; save model settings in worker reports.
- Record per-font regressions and limitations; no whole-font class kerning or native Glyphs validation claim.

## 2026-12-06 — Exact staged pair solver

- Split pair search into geometry feasibility, interaction/profile lower bounds and local-balance refinement.
- Prune only by nonnegative lower bounds; retain the complete search grid, objective and deterministic ties.
- Build glyph fields lazily and reuse interaction intermediates within a candidate; save no solver stages.
- Route the Glyphs worker through the shared fit implementation and include search counts in final reports.
- Match frozen exhaustive shifts and boundary flags on all 46 samples / 1,399 pair observations.

## 2026-12-06 — Live calculation progress

- Add phase/pair progress, percent, activity spinner and elapsed time to the Glyphs window.
- Yield during main-thread glyph inventory/raster preparation and freeze source geometry before yielding.
- Stream transient numerical progress over stdout through a bounded latest-event mailbox; save no stage checkpoints.
- Support preparation cancellation and reject stale/reentrant callbacks; replace older open UI versions on relaunch.
- Audit monotonic progress on all 46 samples / 1,399 pairs without changing predictions.

- Follow-up: distinguish expected pair input/no-safe-placement errors from internal ValueError failures, which now abort the worker rather than becoming pair rows.
