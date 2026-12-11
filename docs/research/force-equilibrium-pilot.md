# Directed contour equilibrium: first falsification pilot

Status: exploratory research, 11 December 2026. **Rejected in this parameterization; no production-kernel change.**

[The proposal](../../experiments/force_equilibrium.py) was implemented as a separate raster-contour solver. Each boundary pixel contributes an outward normal estimated from a blurred ink mask. Nearby boundary samples interact through

`U(k) = Σ ΔsₚΔsᵩ [(ρ/λ) exp(d₀(1/ρ−1/λ)) exp(−d/ρ) − w exp(−d/λ)]`,

where `w = max(0,nₚ·r̂) max(0,−nᵩ·r̂)`. The paired control uses the same formula and parameters with `w=1`. All legal integer shifts in `[-19,+12]` pixels are checked; overlapping ink is excluded. On an isolated single contact with `ρ=2`, `λ=8`, `d₀=5`, the analytic potential has its discrete minimum at five pixels, as intended.

This pilot renders at 80 pixels/em with `ρ=2`, `λ=8`, and takes `d₀` from the unkerned `HH` median facing gap in the same font. Thus `HH` supplies a font-specific density scale, not a target field energy. The tested files are SHA-checked against the [frozen manifest](../benchmarks/corpus46-manifest.json). Font metrics are held fixed and author kerning is read with HarfBuzz. Full energy curves, collision flags and the leading attractive contacts at each chosen placement are in the [machine-readable result](force-equilibrium-pilot.json).

| Font | `d₀` px | Pair | Author | Directed | Undirected |
|---|---:|---|---:|---:|---:|
| PT Sans | 14 | AV | −45 | −88 | −175 |
| PT Sans | 14 | AT | −67 | −75 | −162 |
| PT Sans | 14 | To | −128 | −138 | −225 |
| Spectral Regular | 24 | AV | −80 | −125 | −150 |
| Spectral Regular | 24 | AT | −30 | −25 | −50 |
| Spectral Regular | 24 | To | −50 | +150* | 0 |
| Inter Regular | 14 | AV | −75 | −138 | −212 |
| Inter Regular | 14 | AT | −88 | −100 | −238* |
| Inter Regular | 14 | To | −87 | −188 | −238* |

Values are integer font units per 1000 em; `*` marks a search-boundary optimum. The table rounds the author's values for display. On these nine pairs, directed/undirected mean absolute error against author values is **54.2/100.1** units. On the six AV/To pairs shared with the stored current-core result, errors are **77.1/105.9** for directed/undirected versus **26.1** for the current core. This tiny, previously inspected set is a diagnostic, not validation or parameter-selection evidence.

The orientation term has a real effect, but it does not solve the target problem by itself. In PT Sans and Inter it often closes too much. In Spectral it makes `To` open to the positive search boundary. Even `HH` is driven to +112 units in Spectral despite using its metric gap to set `d₀`. For two *finite raster strokes*, the selected shift also differs from the isolated-contact `d₀` because every nearby edge contributes. This exposes the central flaw in the simple proposal: a mathematically calibrated contact distance is not a calibrated whole-glyph or font-wide spacing target.

The implementation has further known limits: raster normals and every-second-pixel contour sampling, no visibility test between attractive samples, and no word-level rhythm term. Altering `d₀` or the radii after reading these residuals would merely fit the familiar corpus. The next valid step is the already planned blinded text-specimen evaluation, then a preregistered font-context candidate on new families. This prototype remains available as a controlled baseline for that study.
