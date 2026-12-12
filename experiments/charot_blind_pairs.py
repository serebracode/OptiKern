"""Frozen two-arm Charot proof: current PairModel versus E25 mean-gap hybrid.

Input must be an unkerned OTF export of the exact Glyphs source. Pair-specific
values are deliberate: the test measures edits on one proof text, not class
quality across the complete font. No source font or production code is edited.
"""
import argparse
import hashlib
import json
from pathlib import Path

import uharfbuzz as hb
from PIL import ImageFont
from fontTools.ttLib import TTFont

from experiments.font_benchmark import loss, render_pair
from experiments.naive_baseline_benchmark import glyph_rows, predict
from optikern.directional_field import Config, PairModel
from optikern.proofing import proof_pairs
from optikern.strength import quantize_kerning
from optikern.white_space import WhiteSpacePairModel

SIZE = 80
CORE_STRENGTH = 89  # The designer's reported working setting on Charot.
HYBRID_GATE = 37.5
HYBRID_STRENGTH = 38  # Frozen E25 candidate.


def calculate(font_path, text):
    data = font_path.read_bytes()
    with TTFont(font_path) as tt:
        upm = tt['head'].unitsPerEm
        cmap = tt.getBestCmap() or {}
        if 'kern' in tt or ('GPOS' in tt and any(
                feature.FeatureTag == 'kern' for feature in tt['GPOS'].table.FeatureList.FeatureRecord)):
            raise ValueError('Input export contains kerning')
    inventory = [''.join(p) for p in proof_pairs(text)]
    missing = sorted({c for p in inventory for c in p if ord(c) not in cmap})
    if missing:
        raise ValueError('Missing proof characters: ' + ''.join(missing))
    hbfont = hb.Font(hb.Face(data)); hbfont.scale = (upm, upm)

    def advance(char):
        buffer = hb.Buffer(); buffer.add_str(char); buffer.guess_segment_properties()
        hb.shape(hbfont, buffer, {'kern': False, 'liga': False, 'clig': False})
        return sum(pos.x_advance for pos in buffer.glyph_positions)

    raster = ImageFont.truetype(str(font_path), SIZE, layout_engine=ImageFont.Layout.BASIC)
    fine = ImageFont.truetype(str(font_path), upm, layout_engine=ImageFont.Layout.BASIC)

    def masks(pair):
        return render_pair(raster, pair, SIZE, advance=advance(pair[0]) * SIZE / upm, raqm=False)

    field_cfg = Config(sigmas=(SIZE / 16, SIZE / 8))
    core_cfg = Config(sigmas=(SIZE / 16, SIZE / 8), movement_weight=2)
    references = {}
    for pair in ('HH', 'nn'):
        mask, band = masks(pair)
        references[pair] = (PairModel(*mask, band, [0], field_cfg).measure(0),
                            WhiteSpacePairModel(*mask, band, [0], core_cfg).measure(0))
    chars = sorted(set(''.join(inventory)) | {'H', 'n'})
    geometry = {c: glyph_rows(fine, c) for c in chars}
    geometry['_advances'] = {c: advance(c) for c in chars}
    from experiments.naive_baseline_benchmark import facing_gaps
    for pair in ('HH', 'nn'):
        left, right = geometry[pair[0]], geometry[pair[1]]
        geometry[pair + '_pair'] = {
            'gaps': facing_gaps(left, right, geometry['_advances'][pair[0]]),
            'bbox': geometry['_advances'][pair[0]] - left[:, 2].max() + right[:, 1].min()}
    shifts = range(round(-.24 * SIZE), round(.15 * SIZE) + 1)
    rows = []
    for pair in inventory:
        mask, band = masks(pair)
        reference = 'nn' if pair[0].islower() and pair[1].islower() else 'HH'
        field_ref, core_ref = references[reference]
        field = PairModel(*mask, band, shifts, field_cfg)
        scores = []
        for k in shifts:
            metrics = field.measure(k)
            if metrics is not None:
                scores.append((loss(metrics, field_ref, field_cfg, 'directional')
                               + 2 * abs(k) / field.height, abs(k), k))
        if not scores:
            raise ValueError('No valid field placement: ' + pair)
        field_px = min(scores)[2]
        field_raw = field_px * 1000 / SIZE
        core = WhiteSpacePairModel(*mask, band, shifts, core_cfg)
        core_px, _, _ = core.fit(core_ref)
        mean_raw = predict(pair, geometry, 1000 / upm)['mean_gap']
        core_value = quantize_kerning(core_px * upm / SIZE * CORE_STRENGTH / 100)
        hybrid_value = (quantize_kerning(mean_raw * upm / 1000 * HYBRID_STRENGTH / 100)
                        if abs(field_raw) >= HYBRID_GATE else 0)
        rows.append({'pair': pair, 'glyphs': [cmap[ord(c)] for c in pair],
                     'field_raw_1000': field_raw, 'mean_gap_raw_1000': mean_raw,
                     'core_raw_1000': core_px * 1000 / SIZE,
                     'core_value': core_value, 'hybrid_value': hybrid_value})
    return {'export_sha256': hashlib.sha256(data).hexdigest(), 'upm': upm,
            'text': text, 'size': SIZE, 'core_strength': CORE_STRENGTH,
            'hybrid_gate': HYBRID_GATE, 'hybrid_strength': HYBRID_STRENGTH,
            'rows': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, required=True)
    parser.add_argument('--text', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = calculate(args.font, args.text.read_text())
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print('pairs', len(result['rows']), 'core_nonzero', sum(r['core_value'] != 0 for r in result['rows']),
          'hybrid_nonzero', sum(r['hybrid_value'] != 0 for r in result['rows']))


if __name__ == '__main__':
    main()
