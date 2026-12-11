"""Compare rowwise field-mass location at author and model AV/AT placements."""

import argparse
import json
import statistics
from pathlib import Path

import numpy as np

from experiments.compare_strength_corpora import load_cohorts, prediction
from experiments.vertical_interaction_profile import profile


def location(item, kern):
    measured = profile(item, round(kern * 80 / 1000))
    if not measured['safe']:
        return None
    y = np.asarray(measured['row_y'])
    mass = np.asarray(measured['row_interaction'])
    top, bottom = measured['band']
    body = (y >= top) & (y < bottom)
    yy = (y[body] - top) / (bottom - top)
    mm = mass[body]
    if mm.sum() <= 0:
        return None
    mm /= mm.sum()
    return {'centroid': float(np.dot(yy, mm)),
            'upper_half_mass': float(mm[yy < .5].sum()),
            'energy': measured['energy'],
            'body_fraction': measured['body_interaction_fraction']}


def one_style(items, authors, models, name):
    row = {'font': name}
    for pair in ('AV', 'AT'):
        row[pair] = {'author': location(items[pair], authors[pair]),
                     'model89': location(items[pair], models[pair])}
    if any(v is None for pair in ('AV', 'AT') for v in row[pair].values()):
        return None
    return row


def summarize(rows):
    def values(which, metric):
        return [r['AT'][which][metric] - r['AV'][which][metric] for r in rows]
    result = {'styles': len(rows), 'rows': rows}
    for which in ('author', 'model89'):
        result[which] = {}
        for metric in ('centroid', 'upper_half_mass', 'body_fraction'):
            v = values(which, metric)
            result[which][metric] = {'median_AT_minus_AV': statistics.median(v),
                                      'AT_below_AV_count': sum(x < 0 for x in v)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, _ = load_cohorts(root, args.font_dir)
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    modes = {f['name']: f['mode'] for f in
             json.loads((root / 'equidistant-attention46.json').read_text())['fonts']}
    authors46 = {(r['font'], r['pair']): r
                 for r in cohorts['frozen46_native_eight_pairs']}
    rows46 = []
    for i, saved in enumerate(native['fonts']):
        label = saved['sample_label']
        if modes[label] != 'proportional':
            continue
        capture = json.loads((args.data_dir / f'optikern-native46-aa-{i:02d}.json').read_text())
        if capture['family'] != saved['family']:
            raise ValueError('Capture/report mismatch')
        items = {x['pair']: x for x in capture['masters'][0]['pairs']}
        author = {p: authors46[(label, p)]['author'] for p in ('AV', 'AT')}
        model = {p: prediction(authors46[(label, p)], 89) for p in ('AV', 'AT')}
        row = one_style(items, author, model, label)
        if row:
            rows46.append(row)
    authors9 = {(r['font'], r['pair']): r for r in cohorts['authored9_native_subset']}
    rows9 = []
    for family in ('Founder', 'Startup', 'Taler'):
        capture = json.loads((args.data_dir / f'optikern-native-{family}-coverage-aa.json').read_text())
        for master in capture['masters']:
            label = family + '-' + master['name']
            items = {x['pair']: x for x in master['pairs']}
            author = {p: authors9[(label, p)]['author'] for p in ('AV', 'AT')}
            model = {p: prediction(authors9[(label, p)], 89) for p in ('AV', 'AT')}
            row = one_style(items, author, model, label)
            if row:
                rows9.append(row)
    result = {'native46_proportional': summarize(rows46),
              'authored9_native': summarize(rows9),
              'method': 'Field interaction mass integrated per row inside common body band; positions rounded to 80px raster',
              'limits': ['Descriptive only; no new model or fitted coefficient.',
                         'The current field already includes a three-band profile penalty.',
                         'These cohorts were inspected during previous research.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for key in ('native46_proportional', 'authored9_native'):
        print(key, result[key]['styles'], result[key]['author'], result[key]['model89'])


if __name__ == '__main__':
    main()
