# Do a few contacts dominate the visible-force equilibrium?

Status: descriptive diagnostic, 12 December 2026; no solver change. The [reproduction script](../../experiments/contact_dominance_diagnostic.py) uses the frozen directed force at its saved quarter-pixel root for AV, AT and To in the three new OFL families. It decomposes force by emitting contour sample and vertical band. It then identifies the strongest 10% of contributing samples **at the original root**, omits those same sample identities at every integer search position, and finds the resulting positive-to-negative crossing. This is a sensitivity test, not a proposed production rule or a new fit. Full values are in [JSON](contact-dominance-diagnostic.json).

| Family | Pair | Share of absolute force from top 10% | Change in root after their removal, px |
|---|---|---:|---:|
| Manrope | AV | 40.4% | +0.22 |
| Manrope | AT | 48.3% | −1.96 |
| Manrope | To | 34.7% | −0.67 |
| Alegreya Sans | AV | 24.0% | +0.05 |
| Alegreya Sans | AT | 32.4% | −0.76 |
| Alegreya Sans | To | 27.1% | −0.22 |
| Lora | AV | 33.4% | −0.14 |
| Lora | AT | 44.0% | −2.78 |
| Lora | To | 45.4% | −3.11 |

Lora `To` is sensitive: its root moves from about **+5.58 px** to **+2.47 px** (roughly +70 to +31 units/1000 em), while the author kern is −49. Removing the strongest contacts does **not** fix the direction of the error. The comparable share in Lora `AT` is 44.0%; removing its strongest contacts moves its root from about −1.62 to −4.40 px, away from the author value of −24 units/1000 em. Manrope `AT` has an even larger top-decile share (48.3%). High concentration is therefore not specific to the conspicuous Lora `To` failure.

At the Lora `To` root, positive contributions sum to about +0.0247 force units and negative contributions to −0.0223. The top, middle and bottom thirds of the active vertical span contribute approximately +0.0004, +0.0093 and −0.0073 net force. This is a cross-region balance with relatively weak total interaction, not one isolated patch dictating the entire answer. It is still an incomplete local-force model; this diagnostic cannot identify the correct target spacing. Do not add a top-contact cap on this evidence.
