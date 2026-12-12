"""Score finished A/B Glyphs copies after the designer saves both.

Run inside Glyphs Python. The private key is read only after both work copies
exist. This counts changed effective pair values, not the number of UI actions.
"""
import json
from pathlib import Path

from GlyphsApp import Glyphs


def effective(font, master_id, left, right):
    first, second = font.glyphs[left], font.glyphs[right]
    candidates = ((left, right), (left, second.leftKerningKey),
                  (first.rightKerningKey, right),
                  (first.rightKerningKey, second.leftKerningKey))
    for pair in candidates:
        value = font.kerningForPair(master_id, *pair)
        if value is not None:
            return value
    return 0


def glyph_signature(glyph, master_id):
    layer = glyph.layers[master_id]
    return (layer.width,
            [(path.closed, [(node.position.x, node.position.y, str(node.type))
                            for node in path.nodes]) for path in layer.paths],
            [(component.componentName, tuple(component.transform))
             for component in layer.components],
            glyph.leftKerningGroup, glyph.rightKerningGroup)


def score(initial_dir, working_dir, values_path, key_path):
    initial_dir = Path(initial_dir)
    working_dir = Path(working_dir)
    values = json.loads(Path(values_path).read_text())
    key = json.loads(Path(key_path).read_text())
    result = {}
    for label, method in key['arms'].items():
        name = 'Charot Test ' + label + '.glyphs'
        first = Glyphs.open(str(initial_dir / name), showInterface=False)
        final = Glyphs.open(str(working_dir / name), showInterface=False)
        if len(first.glyphs) != len(final.glyphs) or first.upm != final.upm:
            raise ValueError('The test copies no longer share the same inventory or UPM')
        before_master = first.masters[0].id
        after_master = final.masters[0].id
        changed = []
        names = {name for row in values['rows'] for name in row['glyphs']}
        for name in names:
            if glyph_signature(first.glyphs[name], before_master) != glyph_signature(final.glyphs[name], after_master):
                raise ValueError('Proof glyph geometry, width, or group changed: ' + name)
        for row in values['rows']:
            left, right = row['glyphs']
            before = effective(first, before_master, left, right)
            after = effective(final, after_master, left, right)
            if before != row[method + '_value']:
                raise ValueError('Initial copy changed: ' + row['pair'])
            if before != after:
                changed.append({'pair': row['pair'], 'from': before, 'to': after,
                                'absolute_delta': abs(after - before)})
        result[label] = {'method': method, 'changed_distinct_pairs': len(changed),
                         'sum_absolute_delta': sum(row['absolute_delta'] for row in changed),
                         'changes': changed}
    return result
