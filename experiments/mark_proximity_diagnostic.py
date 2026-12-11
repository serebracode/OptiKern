"""Measure added upper ink proximity to the opposing glyph on E23 pairs."""

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import ImageFont
from scipy.ndimage import distance_transform_edt
from scipy.stats import rankdata

from experiments.font_benchmark import render_pair
from experiments.height_accent_benchmark import SIZE


def shift(mask, dx, pad=32):
    result = np.pad(np.asarray(mask, dtype=bool), pad)
    if abs(dx) >= pad:
        raise ValueError('Shift exceeds margin')
    if dx > 0:
        result[:, dx:] = result[:, :-dx].copy()
        result[:, :dx] = False
    elif dx < 0:
        result[:, :dx] = result[:, -dx:].copy()
        result[:, dx:] = False
    return result


def auc(rows, key):
    positives = np.array([r['changed_author_both_nonzero'] for r in rows], dtype=bool)
    if positives.sum() == 0 or (~positives).sum() == 0:
        return None
    scores = rankdata([-r[key] for r in rows])
    return float((scores[positives].sum() - positives.sum() * (positives.sum() + 1) / 2)
                 / (positives.sum() * (~positives).sum()))


def summarize(rows):
    if not rows:
        return None
    changed = [r for r in rows if r['changed_author_both_nonzero']]
    unchanged = [r for r in rows if r['both_nonzero'] and not r['changed_author_both_nonzero']]
    return {'n': len(rows), 'both_nonzero': len(changed) + len(unchanged),
            'changed': len(changed),
            'median_min_distance_changed_px': (statistics.median(r['minimum_distance_px'] for r in changed)
                                               if changed else None),
            'median_min_distance_unchanged_px': (statistics.median(r['minimum_distance_px'] for r in unchanged)
                                                 if unchanged else None),
            'auc_minus_min_distance_both_nonzero': auc(changed + unchanged, 'minimum_distance_px'),
            'auc_minus_q10_distance_both_nonzero': auc(changed + unchanged, 'q10_distance_px'),
            'auc_near_fraction_both_nonzero': (None if not changed or not unchanged else
                                              auc([{**r, 'negative_near': -r['near_fraction_5px']}
                                                   for r in changed + unchanged], 'negative_near'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--ablation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    ablation = json.loads(args.ablation.read_text())
    if len(manifest['fonts']) != len(ablation['fonts']):
        raise ValueError('Source/report length mismatch')
    output = []
    for entry, saved in zip(manifest['fonts'], ablation['fonts']):
        if entry['file'] != saved['file']:
            raise ValueError('Source/report order mismatch')
        path = args.font_dir / entry['file']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError('Frozen source hash mismatch')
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
                               advance=advance(pair[0]) * SIZE / face.upem, raqm=False)

        base_tops = {}
        for item in saved['rows']:
            base = item['base']
            side = 0 if base in ('AV', 'AT') else 1
            if base not in base_tops:
                masks, band = render(base)
                base_tops[base] = band[1] - np.flatnonzero(masks[side].any(axis=1))[0]
            masks, band = render(item['variant'])
            cut = max(0, band[1] - base_tops[base])
            mark = np.zeros_like(masks[side])
            mark[:cut] = masks[side][:cut]
            dx = round(item['model_base'] * SIZE / 1000)
            mark = shift(mark, dx if side == 1 else 0)
            other = shift(masks[1 - side], dx if side == 0 else 0)
            distances = distance_transform_edt(~other)[mark]
            if not len(distances):
                continue
            both = abs(item['author_base']) >= .5 and abs(item['author_variant']) >= .5
            row = {'family': entry['family'], 'file': entry['file'],
                   'category': entry['category'], 'base': base, 'variant': item['variant'],
                   'both_nonzero': both,
                   'changed_author_both_nonzero': (both and
                                                    abs(item['author_variant'] - item['author_base']) >= .5),
                   'minimum_distance_px': float(distances.min()),
                   'q10_distance_px': float(np.quantile(distances, .1)),
                   'near_fraction_5px': float(np.mean(distances <= 5)),
                   'author_delta': item['author_variant'] - item['author_base'],
                   'model_delta': item['model_variant'] - item['model_base'],
                   'trimmed_delta': item['candidate_variant'] - item['model_base']}
            output.append(row)
    proportional = [r for r in output if r['category'] == 'proportional']
    by_base = defaultdict(list)
    for row in proportional:
        by_base[row['base']].append(row)
    report = {'experiment': 'E24 upper-mark proximity diagnostic',
              'all_proportional': summarize(proportional),
              'by_base': {base: summarize(rows) for base, rows in sorted(by_base.items())},
              'rows': output,
              'limits': ['Distance measured at rounded model base placement, not an author placement.',
                         'The upper mask is a synthetic difference by height, not semantic mark segmentation.',
                         'Development cohort only; AUC is descriptive, not a held-out classifier.']}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    print('all', report['all_proportional'])
    for base, summary in report['by_base'].items():
        print(base, summary)


if __name__ == '__main__':
    main()
