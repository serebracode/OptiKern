"""E23: remove upper-mark ink from the field while guarding full outlines."""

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
from experiments.height_accent_benchmark import PAIRS, SIZE, STRENGTH
from optikern.directional_field import Config, NoSafePlacementError, PairModel
from optikern.strength import quantize_kerning


def one(job):
    entry, saved, directory = job
    path = directory / entry['file']
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry['sha256'] or entry['file'] != saved['file']:
        raise ValueError('Source/report mismatch')
    face = hb.Face(data)
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    raster = ImageFont.truetype(str(path), SIZE, layout_engine=ImageFont.Layout.BASIC)

    def advance(text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {'kern': False, 'liga': False, 'clig': False})
        return sum(p.x_advance for p in buffer.glyph_positions)

    def render(pair):
        return render_pair(raster, pair, SIZE,
                           advance=advance(pair[0]) * SIZE / face.upem,
                           raqm=False)

    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    hh_masks, hh_band = render('HH')
    reference = PairModel(*hh_masks, hh_band, (0,), cfg).measure(0)
    observed = {(r['base'], r['variant']): r for r in saved['rows']}
    rows = []
    for base, variants in PAIRS.items():
        base_masks, base_band = render(base)
        side = 0 if base in ('AV', 'AT') else 1
        top = base_band[1] - np.flatnonzero(base_masks[side].any(axis=1))[0]
        for variant in variants:
            prior = observed.get((base, variant))
            if prior is None:
                continue
            masks, band = render(variant)
            trimmed = [np.array(m, copy=True) for m in masks]
            cut = max(0, band[1] - top)
            removed = int(np.count_nonzero(trimmed[side][:cut]))
            trimmed[side][:cut] = False
            if not all(m.any() for m in trimmed):
                continue
            try:
                shift, _, _ = PairModel(*trimmed, band, range(-19, 13), cfg).fit(reference)
            except NoSafePlacementError:
                continue
            full = PairModel(*masks, band, (shift,), cfg)
            safe = full._placement(shift) is not None
            trimmed_value = quantize_kerning(shift * face.upem / SIZE * STRENGTH / 100) * 1000 / face.upem
            candidate = trimmed_value if safe else prior['model_variant']
            rows.append({'family': entry['family'], 'file': entry['file'],
                         'category': entry['category'], 'base': base, 'variant': variant,
                         'author_base': prior['author_base'],
                         'author_variant': prior['author_variant'],
                         'model_base': prior['model_base'],
                         'model_variant': prior['model_variant'],
                         'trimmed_variant': trimmed_value,
                         'candidate_variant': candidate,
                         'removed_ink_pixels': removed,
                         'full_outline_safe': safe})
    return {'file': entry['file'], 'family': entry['family'],
            'category': entry['category'], 'rows': rows}


def summarize(rows):
    if not rows:
        return None
    families = defaultdict(list)
    for r in rows:
        families[r['family']].append(r)

    def delta_error(r, key):
        return abs((r[key] - r['model_base']) - (r['author_variant'] - r['author_base']))

    return {'n': len(rows), 'families': len(families),
            'full_outline_fallbacks': sum(not r['full_outline_safe'] for r in rows),
            'removed_ink': sum(r['removed_ink_pixels'] > 0 for r in rows),
            'changed_prediction': sum(abs(r['candidate_variant'] - r['model_variant']) > .5 for r in rows),
            'baseline_delta_mae': statistics.mean(delta_error(r, 'model_variant') for r in rows),
            'candidate_delta_mae': statistics.mean(delta_error(r, 'candidate_variant') for r in rows),
            'baseline_absolute_mae': statistics.mean(abs(r['model_variant'] - r['author_variant']) for r in rows),
            'candidate_absolute_mae': statistics.mean(abs(r['candidate_variant'] - r['author_variant']) for r in rows),
            'family_balanced_delta_mae': {
                key: statistics.mean(statistics.mean(delta_error(r, key) for r in group)
                                     for group in families.values())
                for key in ('model_variant', 'candidate_variant')},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    baseline = json.loads(args.baseline.read_text())
    if len(manifest['fonts']) != len(baseline['fonts']):
        raise ValueError('Font count mismatch')
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fonts = []
        for result in pool.map(one, [(entry, saved, args.font_dir)
                                     for entry, saved in zip(manifest['fonts'], baseline['fonts'])]):
            fonts.append(result)
            print(result['file'], len(result['rows']), flush=True)
    proportional = [r for f in fonts if f['category'] == 'proportional' for r in f['rows']]
    both_nonzero = [r for r in proportional
                    if abs(r['author_base']) >= .5 and abs(r['author_variant']) >= .5]
    report = {'experiment': 'E23 upper-mark field ablation, full-outline safety',
              'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
              'strength': STRENGTH,
              'all_proportional': summarize(proportional),
              'both_nonzero': summarize(both_nonzero),
              'by_base': {base: summarize([r for r in proportional if r['base'] == base])
                          for base in PAIRS},
              'by_base_both_nonzero': {base: summarize([r for r in both_nonzero if r['base'] == base])
                                      for base in PAIRS},
              'fonts': fonts,
              'limits': ['Development cohort selected after E21 observations.',
                         'Known base/accent pair is supplied only for this mechanism ablation.',
                         'No native Glyphs rendering or blinded visual assessment.']}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    print('all', report['all_proportional'])
    print('both_nonzero', report['both_nonzero'])
    for base, summary in report['by_base_both_nonzero'].items():
        print(base, summary)


if __name__ == '__main__':
    main()
