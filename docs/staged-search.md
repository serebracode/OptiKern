# Exact staged search — no saved stages

The process is split by mathematical dependency and cost, not by arbitrary batches or a guessed coarse-to-fine optimum. No solver stage is saved to disk. Per-candidate intermediates exist in memory only; the existing final preview/report remains an output, not a checkpoint.

## Unchanged objective

For an allowed integer displacement d, minimize:

F(d) = |log(max(E(d), 1e-12) / E_ref)|
       + balance_weight * R(d)
       + profile_weight * sum(abs(V(d) - V_ref))
       + clearance_weight * max(0, 1 - clearance(d) / min(sigmas))²
       + movement_weight * abs(d) / reference_band_height.

E is the existing multiscale attention-normalized interaction, R the existing *local* vector-compensation residual, V the existing vertical mass distribution. The full registered silhouettes, both field scales, reference, raster resolution, search interval and deterministic tie break (F, abs(d), d) are retained. All weights are finite and nonnegative, as checked by Config validation.

## Dependency stages

1. **Geometry feasibility and placement lower bound.** Test collision and minimum raster clearance for all registered positions. Reject infeasible positions before building fields. Sum the known clearance and movement penalties to get L0(d). Examine candidates in increasing L0, with abs(d), d as ordering ties. Once a feasible candidate provides objective B, L0(d) > B proves that d cannot win. If every position is geometrically invalid, no field convolutions are performed.
2. **Full-scale interaction and profile lower bound.** Build/reuse each complete glyph's fields on demand. Compute the A-side weighted interaction, intensity E and vertical distribution V for the surviving candidate. L1(d) = L0(d) + energy mismatch + profile mismatch. If L1(d) > B, reject without computing the local vector residual. This is not a low-resolution estimate: both original scales and the complete geometry are used.
3. **Local balance refinement.** For remaining candidates compute the complementary B-side contributions, the local compensation vector and its magnitude. Reuse the exact intermediate interactions from stage 2. Complete F, apply the original tie break and update B. The next position uses the tighter bound.

Since R(d) >= 0, F(d) >= L1(d) >= L0(d). Pruning on a strictly worse bound therefore preserves the global minimum **on the original registered discrete search grid**, even if the function is nonmonotonic or has multiple minima. Equal bounds are not discarded. The implementation adds a conservative floating-point margin before pruning; the final objective retains the old addition order.

## Conceptual reason

The glyph's intrinsic field is independent of the candidate displacement and can be reused. Pair feasibility depends only on registered ink and placement. Aggregate interaction can be measured before asking how directed tensions compensate *locally*. Computing local compensation only for candidates that can still win changes the amount of work, not the perceptual hypothesis. No glyph identities, scripts or inside-shape differences are discarded to accelerate this search. Approximate kerning groups are not used as proof of equal full-field interactions.

A coarse scan followed by a narrow neighborhood is not used: the current objective is not guaranteed unimodal, and raster downsampling can remove marks, holes or thin protrusions. Exact equivalences and nonnegative lower bounds justify work removal; visual similarity alone does not.

## Integration and verification

`PairModel.fit(reference)` uses staged search. `fit(reference, staged=False)` retains exhaustive evaluation as a comparison path. The Glyphs subprocess uses the common fit implementation rather than maintaining its own objective loop. `search_stats` reports feasible/rejected/pruned/evaluated counts; it is diagnostic metadata, not resumable state.

Tests compare staged/exhaustive shifts, full metrics and objective on asymmetric multicomponent shapes with zero and nonzero movement penalties; verify strict bounds/ties, useful pruning and no field construction for all-colliding pairs. `experiments.staged_benchmark` compares the selected displacement and boundary status against frozen exhaustive predictions for all 46 corpus samples. It writes only the final developer benchmark report.

## Measured 46-sample comparison

All 1,399 pair observations selected exactly the same shifts and boundary flags as the frozen exhaustive baseline. Both runs use the same 46 pinned binaries, regularized weight 2.0, 80 px/em, complete 32-position grid and four worker processes. The timing comparison measures one directional fit per pair, including rendering and preparation; it does not compare one variant against an older multi-variant benchmark.

| Work | Full search | Staged search |
|---|---:|---:|
| Registered placements | 44,768 | 44,768 |
| Geometry-infeasible placements | 13,611 | 13,611 |
| Energy evaluations | 31,157 | 15,320 |
| Full local-balance evaluations | 31,157 | 5,932 |
| Wall time, seconds | 99.35 | 35.45 |

This run removes 50.8% of energy evaluations and 81.0% of local-balance evaluations, with an observed wall-time speedup of 2.80x. It is one same-protocol timing comparison, not a universal performance guarantee. The theorem concerns the unchanged discrete objective; perceptual quality remains that of the existing experimental model.

Raw records: benchmarks/staged46-results.json, benchmarks/exhaustive46-timing.json, benchmarks/staged46-comparison.json. No partial solver state is persisted by the tool.
