"""Audit kerning error by font-relative ink height, descender and over-cap reach."""

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import ImageFont

from experiments.font_benchmark import render_pair


def occupied(mask, baseline):
    ys = np.flatnonzero(np.asarray(mask).any(axis=1))
    if not len(ys):
        raise ValueError('Empty glyph mask')
    return {'top': float(baseline - ys[0]),
            'below': float(max(0, ys[-1] - baseline + 1)),
            'rows': set(map(int, ys))}


def classify(a, b, cap_height, x_height):
    # Thresholds are intrinsic to the font's measured H/n heights, not names
    # of the pair under test. They are descriptive bins, not a kern rule.
    difference = max(cap_height - x_height, 1.)
    over_cap = max(a['top'], b['top']) > cap_height + max(2., .15 * difference)
    descender = max(a['below'], b['below']) > max(2., .1 * difference)
    midpoint = (cap_height + x_height) / 2
    high = (a['top'] > midpoint, b['top'] > midpoint)
    if over_cap:
        return 'above_cap'
    if descender:
        return 'below_baseline'
    if high == (True, True):
        return 'both_high'
    if high == (False, False):
        return 'both_low'
    return 'mixed_height'


def summarize(rows):
    if not rows:
        return None
    errors = [r['baseline'] - r['author'] for r in rows]
    families = defaultdict(list)
    for row in rows:
        families[row['family']].append(abs(row['baseline'] - row['author']))
    return {'n': len(rows), 'families': len(families),
            'mae': statistics.mean(map(abs, errors)),
            'signed_mean': statistics.mean(errors),
            'family_balanced_mae': statistics.mean(statistics.mean(v) for v in families.values()),
            'author_nonzero': sum(r['author'] != 0 for r in rows),
            'examples': sorted({r['pair'] for r in rows})[:14]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--predictions', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    predictions = json.loads(args.predictions.read_text())
    if len(manifest['fonts']) != len(predictions['fonts']):
        raise ValueError('Manifest/prediction length mismatch')
    result_rows = []
    for entry, saved in zip(manifest['fonts'], predictions['fonts']):
        path = args.font_dir / entry['file']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry['sha256'] or entry['sha256'] != saved['sha256']:
            raise ValueError('Source hash mismatch')
        if entry['category'] != 'proportional':
            continue
        face = hb.Face(data)
        font = hb.Font(face)
        font.scale = (face.upem, face.upem)
        raster = ImageFont.truetype(str(path), 80, layout_engine=ImageFont.Layout.BASIC)

        def advance(text):
            buffer = hb.Buffer()
            buffer.add_str(text)
            buffer.guess_segment_properties()
            hb.shape(font, buffer, {'kern': False, 'liga': False, 'clig': False})
            return sum(p.x_advance for p in buffer.glyph_positions)

        def render(pair):
            return render_pair(raster, pair, 80,
                               advance=advance(pair[0]) * 80 / face.upem, raqm=False)

        h, hband = render('HH')
        n, nband = render('nn')
        cap = occupied(h[0], hband[1])['top']
        xheight = occupied(n[0], nband[1])['top']
        if cap <= xheight:
            raise ValueError('Unexpected H/n height ordering')
        for item in saved['rows']:
            if 'error' in item['predictions']['baseline']:
                continue
            pair = item['pair']
            masks, band = render(pair)
            a, b = (occupied(mask, band[1]) for mask in masks)
            common = len(a['rows'] & b['rows'])
            union = len(a['rows'] | b['rows'])
            result_rows.append({'family': entry['family'], 'font': entry['file'],
                                'pair': pair, 'group': classify(a, b, cap, xheight),
                                'author': item['author'],
                                'baseline': item['predictions']['baseline']['strengths']['89'],
                                'top_difference_ratio': abs(a['top'] - b['top']) / cap,
                                'row_overlap_ratio': common / union,
                                'above_cap_ratio': max(0., max(a['top'], b['top']) - cap) / cap,
                                'below_baseline_ratio': max(a['below'], b['below']) / cap})
        print('measured', entry['file'], flush=True)

    groups = sorted({r['group'] for r in result_rows})
    result = {'source': 'Hash-pinned OFL 46 compiled font corpus, Pillow BASIC 80px',
              'strength': 89, 'rows': result_rows,
              'all': summarize(result_rows),
              'by_group': {group: {'all': summarize([r for r in result_rows if r['group'] == group]),
                                   'nonzero': summarize([r for r in result_rows
                                                         if r['group'] == group and r['author'] != 0])}
                           for group in groups},
              'limits': ['Groups use H/n ink heights only as font-internal measurement anchors.',
                         'An above-cap contour is not necessarily a diacritic; a below-baseline contour is not necessarily a descender.',
                         'Author zero may mean no recorded kerning, not an approved zero.',
                         'Pre-existing model predictions are reused; no candidate is fitted.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for group in groups:
        print(group, result['by_group'][group]['all'], 'nonzero', result['by_group'][group]['nonzero'])


if __name__ == '__main__':
    main()
