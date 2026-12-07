"""Bounded, ordered pair inventory from a proof text; no font-wide Cartesian scan."""
import re
import unicodedata

LATIN='Hamburgefontsiv AVATAR WAVE To Ta Va.\nLorem ipsum dolor sit amet, consectetur adipiscing elit. «Typography», (forms), 0123456789.'
CYRILLIC='АБВГДЕЁЖЗ ИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ\nСъешь ещё этих мягких французских булок, да выпей чаю. «Текст», (форма), 0123456789.'
SAMPLES=(('Mixed',LATIN+'\n\n'+CYRILLIC),('Latin',LATIN),('Cyrillic',CYRILLIC))


def proof_pairs(text,max_pairs=512):
    if not text.strip():raise ValueError('Enter a proof text first')
    if len(text)>12000:raise ValueError('Use a shorter proof text (up to 12000 characters)')
    tokens=re.findall(r'/[^/\s]+|[^/]',text)
    pairs=[];seen=set();previous=None
    for token in tokens:
        if token.isspace() or (len(token)==1 and unicodedata.category(token)[0] in ('M','C')):
            previous=None;continue
        key=token[1:] if token.startswith('/') else token
        if previous is not None:
            pair=(previous,key)
            if pair not in seen:
                seen.add(pair);pairs.append(pair)
                if len(pairs)>max_pairs:raise ValueError('Use a shorter sample (up to %d distinct pairs)'%max_pairs)
        previous=key
    if not pairs:raise ValueError('The text needs at least one adjacent glyph pair')
    return pairs
