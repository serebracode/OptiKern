# Whole-font kerning policy

Whole-font means a scan of the entire exported inventory, not blind kerning of
all records. Every excluded glyph has a reason in the local report. This is a
policy for this experimental horizontal model, not a universal list of glyphs
that must never receive any OpenType positioning.

## Diacritics and classes

Precomposed accented letters participate as complete outlines. Glyphs documents
inheritance from base-letter groups and exceptions such as Tö and ïï. Its own
Set Kerning Groups script also examines base components and ligature endpoints.
OptiKern treats original group memberships as representative-class seeds;
aligned, unscaled base components can seed unassigned sides. Unassigned sides
otherwise use geometric candidates. Inheritance does not discard the accent:
full outlines guard all members. A risky inherited pair is fitted individually
and stored as an exception; an unresolved pair gets an explicit zero exception
instead of weakening the whole base-letter group.

Sources: [Glyphs kerning](https://glyphsapp.com/learn/kerning),
[Set Kerning Groups source](https://github.com/schriftgestalt/Glyphs-Scripts/blob/master/Metrics%20%26%20Classes/set%20Kerning%20Groups.py).

Combining marks use anchor positioning; they are not ordinary independent
pair targets. A spacing accent is not automatically a combining mark. Exported
unencoded alternates and ligatures remain eligible when their shapes can be
handled as independent LTR glyphs. [Glyphs diacritics](https://glyphsapp.com/learn/diacritics),
[Glyphs mark positioning](https://handbook.glyphsapp.com/en/single-page/).

## Intentional fixed widths

Tabular figures preserve their intentional equal-width layout. Explicit tabular
suffixes are recognized; a complete ten-digit style with equal positive advances
is also treated as tabular. Proportional figures remain eligible. The inference
and exclusions are reported. Kern On also defaults tabular figures to No
Kerning, but its special-spacing system and pair-frequency/feature analysis are
not reproduced here. [Kern On manual](https://kern-on.com/manual/),
[OpenType pnum/tnum](https://learn.microsoft.com/en-us/typography/opentype/spec/features_pt).

Full-width forms preserve their fixed advance. A fixed-pitch font is not
optically re-kerned. Fraction numerators/denominators and superior/inferior
forms retain their specialized layout in this build. This conservative policy
is not a claim that such glyphs could never have deliberately designed kerning.

## Other records and scripts

Spaces, controls, missing-glyph placeholders and nonpositive-advance records
are not targets for this outline-pair solver. Space kerning can exist in
contextual typography; this model cannot infer it from an empty outline.
Punctuation and symbols such as section and copyright do not have a universal
kerning prohibition and are not blanket-excluded. Their intended extra spacing
needs visual review and future calibrated references.

LTR/neutral Glyphs directions are supported. Joining and complex script shaping,
RTL and vertical layout are reported as unsupported rather than being processed
with an inappropriate Latin-style pair rule. This is distinct from saying those
scripts do not use kerning. OpenType separates optional kern from required dist
and vertical vkrn positioning. [OpenType kern](https://learn.microsoft.com/typography/opentype/spec/features_ko).

## Model limits

Representative classes are approximations, not proven equivalences of the
nonlocal field objective. Clearance checks are conservative checks on the
sampled raster, not continuous-outline proofs. FontForge likewise distinguishes
class guessing from autokerning and exposes a class-error tolerance; our
current compression is not advertised as equivalent to that implementation.
[FontForge lookups](https://fontforge.org/docs/ui/dialogs/lookups.html).
