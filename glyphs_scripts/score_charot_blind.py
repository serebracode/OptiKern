"""Score finished A/B Glyphs copies after the designer saves both.

Run inside Glyphs Python. The private key is read only after both work copies
exist. This counts changed effective pair values, not the number of UI actions.
"""
import json
from pathlib import Path

from GlyphsApp import Glyphs


def resolved(font, master_id, left, right):
    first, second = font.glyphs[left], font.glyphs[right]
    candidates = ((left, right), (left, second.leftKerningKey),
                  (first.rightKerningKey, right),
                  (first.rightKerningKey, second.leftKerningKey))
    for pair in candidates:
        value = font.kerningForPair(master_id, *pair)
        if value is not None:
            return value, pair
    return 0, None


def effective(font, master_id, left, right):
    return resolved(font, master_id, left, right)[0]


def glyph_signature(glyph, master_id):
    layer = glyph.layers[master_id]
    return (layer.width,
            [(path.closed, [(node.position.x, node.position.y, str(node.type))
                            for node in path.nodes]) for path in layer.paths],
            [(component.componentName, tuple(component.transform))
             for component in layer.components],
            glyph.leftKerningGroup, glyph.rightKerningGroup)


def kerning_structure(font, master_id):
    entries = [(str(left), str(right)) for left, rights in font.kerning.get(master_id, {}).items()
               for right, _ in rights.items()]
    left_members = {}
    right_members = {}
    for glyph in font.glyphs:
        if glyph.export:
            left_key = str(glyph.rightKerningKey)
            right_key = str(glyph.leftKerningKey)
            left_members[left_key] = left_members.get(left_key, 0) + 1
            right_members[right_key] = right_members.get(right_key, 0) + 1
    grouped = [(left, right) for left, right in entries
               if left.startswith('@') or right.startswith('@')]
    return {'individual_entries': len(entries) - len(grouped),
            'group_entries': len(grouped),
            'gross_exported_group_combinations': sum(
                left_members.get(left, 0) * right_members.get(right, 0)
                for left, right in grouped)}


def expanded_group_pairs(font, master_id):
    left_members = {}
    right_members = {}
    for glyph in font.glyphs:
        if glyph.export:
            left_members.setdefault(str(glyph.rightKerningKey), []).append(glyph.name)
            right_members.setdefault(str(glyph.leftKerningKey), []).append(glyph.name)
    pairs = set()
    for left, rights in font.kerning.get(master_id, {}).items():
        for right, _ in rights.items():
            left, right = str(left), str(right)
            if left.startswith('@') or right.startswith('@'):
                pairs.update((a, b) for a in left_members.get(left, ())
                             for b in right_members.get(right, ()))
    return pairs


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
            before, _ = resolved(first, before_master, left, right)
            after, key = resolved(final, after_master, left, right)
            if before != row[method + '_value']:
                raise ValueError('Initial copy changed: ' + row['pair'])
            if before != after:
                entry_type = ('group' if key and any(part.startswith('@') for part in key)
                              else 'individual' if key else 'removed')
                changed.append({'pair': row['pair'], 'from': before, 'to': after,
                                'absolute_delta': abs(after - before),
                                'entry_type': entry_type})
        proof_pairs = {tuple(row['glyphs']) for row in values['rows']}
        group_candidates = expanded_group_pairs(final, after_master)
        changed_group_pairs = {pair for pair in group_candidates
                               if effective(first, before_master, *pair)
                               != effective(final, after_master, *pair)}
        result[label] = {'method': method, 'changed_distinct_pairs': len(changed),
                         'sum_absolute_delta': sum(row['absolute_delta'] for row in changed),
                         'initial_kerning_structure': kerning_structure(first, before_master),
                         'final_kerning_structure': kerning_structure(final, after_master),
                         'group_coverage': {
                             'candidate_exported_pairs': len(group_candidates),
                             'changed_effective_pairs': len(changed_group_pairs),
                             'changed_outside_proof': len(changed_group_pairs - proof_pairs)},
                         'changed_proof_pairs_by_entry_type': {
                             name: sum(row['entry_type'] == name for row in changed)
                             for name in ('individual', 'group', 'removed')},
                         'changes': changed}
    return result
