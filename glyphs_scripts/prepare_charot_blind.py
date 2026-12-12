"""Create two anonymous Glyphs proof copies from a frozen zero-kerning source.

Run inside Glyphs Python, passing source, pair-values JSON, private answer key,
and initial-output directory. The source document is only read.
"""
import json
from pathlib import Path

from GlyphsApp import Glyphs


def prepare(source_path, values_path, key_path, output_dir):
    source_path = Path(source_path)
    values = json.loads(Path(values_path).read_text())
    key = json.loads(Path(key_path).read_text())
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if set(key['arms']) != {'A', 'B'} or set(key['arms'].values()) != {'core', 'hybrid'}:
        raise ValueError('Answer key must map A/B to core/hybrid exactly once')
    if source_path.resolve() == output_dir.resolve():
        raise ValueError('Output must differ from source')
    rows = values['rows']
    result = {}
    for label, method in key['arms'].items():
        font = Glyphs.open(str(source_path), showInterface=False)
        if font is None or len(font.masters) != 1:
            raise ValueError('Expected one source master')
        if len(font.kerning) or len(font.kerningRTL) or len(font.kerningVertical):
            raise ValueError('Source kerning is not empty')
        master = font.masters[0]
        font.familyName = 'Charot Test ' + label
        changed = 0
        for row in rows:
            value = row[method + '_value']
            if not value:
                continue
            left, right = row['glyphs']
            font.setKerningForPair(master.id, left, right, value)
            actual = font.kerningForPair(master.id, left, right)
            if actual != value:
                raise ValueError('Kerning read-back mismatch: ' + row['pair'])
            changed += 1
        path = output_dir / ('Charot Test ' + label + '.glyphs')
        font.save(str(path))
        result[label] = {'path': str(path), 'nonzero_pairs': changed, 'master': master.name}
    return result
