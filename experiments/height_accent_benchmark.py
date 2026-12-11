"""E21 matched accented-pair benchmark on frozen OFL fonts."""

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


PAIRS = {
    'AV': ('ÁV', 'ÀV', 'ÄV', 'ÅV'),
    'VA': ('VÁ', 'VÀ', 'VÄ', 'VÅ'),
    'AT': ('ÁT', 'ÀT', 'ÄT', 'ÅT'),
    'TA': ('TÁ', 'TÀ', 'TÄ', 'TÅ'),
    'To': ('Tó', 'Tò', 'Tö', 'Tô'),
    'Ta': ('Tá', 'Tà', 'Tä', 'Tâ'),
}
STRENGTH = 89
SIZE = 80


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

    masks, band = render('HH')
    reference = PairModel(*masks, band, (0,), Config(sigmas=(5., 10.), movement_weight=2.)).measure(0)
    if reference is None or reference.energy <= 0:
        raise ValueError('Invalid HH reference')
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    observations = {}
    for pair in [p for base, variants in PAIRS.items() for p in (base, *variants)]:
        masks, band = render(pair)
        model = PairModel(*masks, band, range(-19, 13), cfg)
        try:
            shift, _, _ = model.fit(reference)
        except NoSafePlacementError:
            observations[pair] = {'error': 'No safe placement'}
            continue
        top = []
        for mask in masks:
            rows = np.flatnonzero(mask.any(axis=1))
            top.append(float(band[1] - rows[0]))
        value = quantize_kerning(shift * face.upem / SIZE * STRENGTH / 100)
        observations[pair] = {
            'author': (advance(pair, True) - advance(pair, False)) * 1000 / face.upem,
            'model': value * 1000 / face.upem,
            'top_px': top,
        }
    rows = []
    for base, variants in PAIRS.items():
        b = observations[base]
        if 'error' in b:
            continue
        side = 0 if base in ('AV', 'AT') else 1
        for variant in variants:
            a = observations[variant]
            if 'error' in a:
                continue
            rows.append({'family': entry['family'], 'file': entry['file'],
                         'category': entry['category'], 'base': base, 'variant': variant,
                         'author_base': b['author'], 'author_variant': a['author'],
                         'model_base': b['model'], 'model_variant': a['model'],
                         'author_delta': a['author'] - b['author'],
                         'model_delta': a['model'] - b['model'],
                         'accent_top_delta_px': a['top_px'][side] - b['top_px'][side]})
    return {'file': entry['file'], 'family': entry['family'],
            'category': entry['category'], 'rows': rows}


def summarize(rows):
    if not rows:
        return None
    families = defaultdict(list)
    for row in rows:
        families[row['family']].append(abs(row['model_delta'] - row['author_delta']))
    unchanged = [r for r in rows if abs(r['author_delta']) < .5]
    changed = [r for r in rows if abs(r['author_delta']) >= .5]
    return {
        'n': len(rows), 'families': len(families),
        'author_unchanged': len(unchanged), 'author_changed': len(changed),
        'median_author_delta': statistics.median(r['author_delta'] for r in rows),
        'median_model_delta': statistics.median(r['model_delta'] for r in rows),
        'delta_mae': statistics.mean(abs(r['model_delta'] - r['author_delta']) for r in rows),
        'family_balanced_delta_mae': statistics.mean(statistics.mean(v) for v in families.values()),
        'unchanged_model_drift_over_5': sum(abs(r['model_delta']) > 5 for r in unchanged),
        'unchanged_model_drift_over_10': sum(abs(r['model_delta']) > 10 for r in unchanged),
        'changed_delta_mae': (statistics.mean(abs(r['model_delta'] - r['author_delta'])
                                              for r in changed) if changed else None),
        'median_accent_top_delta_px': statistics.median(r['accent_top_delta_px'] for r in rows),
    }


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
    rows = [r for font in fonts for r in font['rows']]
    proportional = [r for r in rows if r['category'] == 'proportional']
    report = {
        'experiment': 'E21 matched accented-pair sensitivity',
        'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        'strength': STRENGTH, 'raster_size': SIZE,
        'proportional': summarize(proportional),
        'by_base': {base: summarize([r for r in proportional if r['base'] == base])
                    for base in PAIRS},
        'monospaced_diagnostic': summarize([r for r in rows if r['category'] != 'proportional']),
        'fonts': fonts,
        'limits': ['Development fonts, not independent validation.',
                   'Compiled binary renderer, not native Glyphs rendering.',
                   'Kerning table difference is an empirical proxy, not a perceptual judgment.',
                   'Accented outlines can differ from their base forms beyond the diacritic.'],
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    print('proportional', report['proportional'])
    for base, result in report['by_base'].items():
        print(base, result)


if __name__ == '__main__':
    main()
