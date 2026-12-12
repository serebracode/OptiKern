# Blinded text pilot: reader result

Status: reviewed 12 December 2026; **the visible-contact force model is not accepted for integration**. This follows the [frozen protocol](blind-orientation-protocol.md). The single reader was the type designer; no model parameters changed after the cards were generated. **Primary evidence is the original 80-response submission** (SHA-256 `1d2cdbbf30fa6bcf162d8a6a1473cfad36617384568034e8fe8fc82e5fc2e758`). Four Manrope 40 px Study 1 rows (4–7) were not visually rated. A later chat reply said “не вижу разницы,” but the user clarified that those four cards were not viewed. The 84-row file, preserved separately in the [private research archive](https://github.com/serebracode/OptiKern-research-fonts/tree/b10bbea/blind-study), is therefore **only a sensitivity calculation with four imputed ties**, never a set of 84 visual judgments. The [scorer](../../experiments/score_blind_text.py) decodes both files. Neither source font nor production kernel was changed.

## Primary comparisons

| Blinded comparison | Directed force chosen | Other arm chosen | “Cannot tell” | Total |
|---|---:|---:|---:|---:|
| Directed force vs synthetic-density-aligned uniform force | 5 | 3 | 30 | 38 rated; 4 missing |
| Directed force vs current OptiKern core | 6 | **30** | 6 | 42 |

All 10 rated line judgments in the angular comparison were “cannot tell”; the other two lines were not rated. Its eight decisive answers were on isolated words (5 directed, 3 uniform). In the current-core comparison, words favored the core **21 to 5** with four “cannot tell”; lines favored it **9 to 1** with two “cannot tell”. No complete text sample was identical between its A/B variants after fallback, so none of these “cannot tell” responses was an automatically identical card.

| Family | Angular: directed / uniform / cannot tell | Current-core: directed / core / cannot tell |
|---|---|---|
| Manrope | 1 / 1 / 8, plus 4 missing | 1 / 8 / 5 |
| Alegreya Sans | 2 / 2 / 10 | 3 / 10 / 1 |
| Lora | 2 / 0 / 12 | 2 / 12 / 0 |

The preference for the current core occurs in every family and at both sizes. At 40 px the core receives 16 choices versus 4 for directed force, with one “cannot tell”; at 64 px it receives 14 versus 2, with five “cannot tell”. These are repeated texts from one reader, not 42 independent human observations; no statistical generalization to all fonts follows. The four missing items affect only the angular comparison.

## Fallback check

`undefined` force values were replaced with the **same current-core correction** in both force arms, as fixed before rating. Across the seven source texts, Manrope had 0/30 undefined unique pairs and 0/60 affected occurrences; Alegreya Sans 2/30 and 4/60; Lora 4/30 and 9/60. Restricting to the 24 samples where both force arms defined every adjacent pair gives:

| Comparison on fully defined samples | Directed | Other arm | “Cannot tell” |
|---|---:|---:|---:|
| Angular weighting | 3 | 3 uniform | 14, with 4 missing |
| Current core | 2 | **16 core** | 6 |

Thus the core preference is not an artifact of its use as fallback. The angular comparison is essentially indeterminate even where no fallback occurs. Imputing the four unrated items as ties changes its “cannot tell” count from 30 to 34 (and the fully defined count from 14 to 18); no preference count changes. This sensitivity check does not convert the omissions into observations.

## Interpretation and limits

The shared-contact study shows a small numerical effect of normal-centered weights, but the designer did not perceive a consistent text-rhythm benefit over equal outward-ray weights. The force model is substantially less preferred than the current core in these prepared Latin specimens. This justifies **rejecting this particular force aggregation for production** and spending no further cycle tuning its angle width or radius on these fonts. It does not show that contour orientation, visible white space, or direction-aware fields are unimportant generally: both force arms already use normals to select outward rays.

The cards use one raster backend, 40/64 px sizes, seven short Latin texts and one reader. The current comparator is a fixed raw PairModel with movement penalty 2, not the live Glyphs panel at every UI setting. The same source metrics and glyph images were used within each comparison. A new mathematical candidate must be fixed before testing on further families and should be judged in a fresh blind text set; reusing these three families for selection would make them development data.

The proposed next diagnostic, whether Lora `To` is driven by a few local contacts, is recorded separately in [contact-dominance-diagnostic.md](contact-dominance-diagnostic.md). It does not support an automatic cap on strong contacts.
