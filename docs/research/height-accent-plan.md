# E21 preregistration: height and accent sensitivity

Test whether visible height should condition OptiKern's target or pair grouping.
This is a research-only experiment. The existing kernel and installed Glyphs
instrument remain unchanged.

## Matched accented pairs

On every available proportional style of the frozen 46-font OFL corpus, render
the following six base pairs and four precomposed accented variants for each:

| Base | Variants |
|---|---|
| AV | ÁV, ÀV, ÄV, ÅV |
| VA | VÁ, VÀ, VÄ, VÅ |
| AT | ÁT, ÀT, ÄT, ÅT |
| TA | TÁ, TÀ, TÄ, TÅ |
| To | Tó, Tò, Tö, Tô |
| Ta | Tá, Tà, Tä, Tâ |

All 30 pairs are encoded in each of the 46 frozen fonts; no author values
were read when selecting them. Extract author kerning with HarfBuzz kern on/off
and fit the unchanged binary field solver at 80 px/em, movement weight 2,
Strength 89%, integer font-unit output. Compare the **change** from a base
pair to each accented variant in both author and model values, not just their
separate absolute errors. A useful invariance result would have small model
drift when author kerning is inherited; a useful exception result would show
model drift in the same direction as a documented author exception. Report
family-balanced results and the exact zero/nonzero author-delta counts.

This does not treat all diacritics as ignorable. Glyphs explicitly allows
base-group inheritance and exceptions; marks can intrude into facing space.
Any future rule must inspect the full outline and use geometry, not Unicode
case or a fixed list of accent names. Monospaced fonts are diagnostic only.

## Lower reach and height categories

The 34-pair legacy inventory has almost no diversity within each geometric
height group: both-low means almost entirely `oo/ıı`, and mixed-height means
almost entirely `To/Ta/Vı`. An error difference there is confounded with
letter shape. Use matched synthetic mask ablations for below-baseline reach:
`Tp Tg Ap Ag pA gA pp gg`, with `To Ta AA oo` as controls. All are encoded
in the frozen 46 fonts. For each actual pair, compare the unchanged field
solver's result before and after removing only ink *below the baseline* from
the masks. This isolates sensitivity to lower reach but creates an artificial
outline; the clipped result is not a proposed kern and has no corresponding
author value. A real-font validation should then use new pair shapes and
compare within families, not pool unrelated glyphs as if height were the only
changed variable.

Success is not a reduction on these already inspected fonts alone. Reserve
new families for a later candidate and validate on words/paragraphs in Glyphs.
