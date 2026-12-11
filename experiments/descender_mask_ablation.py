"""E22 synthetic below-baseline mask ablation for field sensitivity."""

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import ImageFont

from experiments.font_benchmark import render_pair
from optikern.directional_field import Config, NoSafePlacementError, PairModel
from optikern.strength import quantize_kerning


PAIRS = ('Tp', 'Tg', 'Ap', 'Ag', 'pA', 'gA', 'pp', 'gg', 'To', 'Ta', 'AA', 'oo')
CONTROLS = {'To', 'Ta', 'AA', 'oo'}
SIZE = 80
STRENGTH = 89


def one(job):
    entry, directory = job
    path = directory / entry['file']
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise ValueError('Frozen source hash mismatch')
    face = hb.Face(data)
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    raster = ImageFont.truetype(str(path), SIZE, layout_engine=ImageFont.Layout.BASIC)

    def advance(text, kern):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {'kern': kern, 'liga': False, 'clig': False})
        return sum(p.x_advance for p in buffer.glyph_positions)

    def render(pair):
        return render_pair(raster, pair, SIZE,
                           advance=advance(pair[0], False) * SIZE / face.upem,
                           raqm=False)

    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    refs = {}
    for pair in ('HH', 'nn'):
        masks, band = render(pair)
        refs[pair] = PairModel(*masks, band, (0,), cfg).measure(0)
        if refs[pair] is None or refs[pair].energy <= 0:
            raise ValueError('Invalid reference')
    rows = []
    for pair in PAIRS:
        masks, band = render(pair)
        clipped = [np.array(m, copy=True) for m in masks]
        removed = sum(np.count_nonzero(m[band[1]:]) for m in clipped)
        for mask in clipped:
            mask[band[1]:] = False
        if any(not m.any() for m in clipped):
            continue
        reference = refs['nn' if pair.islower() else 'HH']
        try:
            full_shift, _, _ = PairModel(*masks, band, range(-19, 13), cfg).fit(reference)
            clipped_shift, _, _ = PairModel(*clipped, band, range(-19, 13), cfg).fit(reference)
        except NoSafePlacementError:
            continue

        def scaled(shift):
            units = quantize_kerning(shift * face.upem / SIZE * STRENGTH / 100)
            return units * 1000 / face.upem

        rows.append({'family': entry['family'], 'file': entry['file'],
                     'category': entry['category'], 'pair': pair,
                     'control': pair in CONTROLS,
                     'removed_ink_pixels': int(removed),
                     'author': (advance(pair, True) - advance(pair, False))
                     * 1000 / face.upem,
                     'full': scaled(full_shift), 'clipped': scaled(clipped_shift),
                     'delta_clipped_minus_full': scaled(clipped_shift) - scaled(full_shift)})
    return {'file': entry['file'], 'family': entry['family'],
            'category': entry['category'], 'rows': rows}


def summarize(rows):
    if not rows:
        return None
    families = defaultdict(list)
    for row in rows:
        families[row['family']].append(abs(row['delta_clipped_minus_full']))
    return {'n': len(rows), 'families': len(families),
            'with_removed_ink': sum(r['removed_ink_pixels'] > 0 for r in rows),
            'changed_prediction': sum(abs(r['delta_clipped_minus_full']) > .5 for r in rows),
            'median_abs_prediction_change': statistics.median(abs(r['delta_clipped_minus_full']) for r in rows),
            'mean_abs_prediction_change': statistics.mean(abs(r['delta_clipped_minus_full']) for r in rows),
            'family_balanced_abs_change': statistics.mean(statistics.mean(v) for v in families.values()),
            'full_author_mae': statistics.mean(abs(r['full'] - r['author']) for r in rows),
            'clipped_author_mae_diagnostic': statistics.mean(abs(r['clipped'] - r['author']) for r in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fonts = []
        for result in pool.map(one, [(f, args.font_dir) for f in manifest['fonts']]):
            fonts.append(result)
            print(result['file'], len(result['rows']), flush=True)
    proportional = [r for f in fonts if f['category'] == 'proportional' for r in f['rows']]
    report = {'experiment': 'E22 below-baseline synthetic-mask ablation',
              'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
              'strength': STRENGTH, 'raster_size': SIZE,
              'all_proportional': summarize(proportional),
              'by_pair': {p: summarize([r for r in proportional if r['pair'] == p]) for p in PAIRS},
              'fonts': fonts,
              'limits': ['The clipped masks are artificial glyphs and have no authored kern.',
                         'This measures solver sensitivity, not visual preference.',
                         'Development cohort only; no new model is fitted.']}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    print('all', report['all_proportional'])
    for pair, result in report['by_pair'].items():
        print(pair, result)


if __name__ == '__main__':
    main()
