"""Test whether vertical field extent adds value beyond predicted kern size."""

import argparse
import json
import statistics
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from experiments.compare_strength_corpora import load_cohorts, prediction
from experiments.vertical_interaction_profile import profile


def extent(item, shift):
    result = profile(item, shift)
    if not result['safe']:
        return None
    top, bottom = result['band']
    values = np.asarray([v for y, v in zip(result['row_y'], result['row_interaction'])
                         if top <= y < bottom], dtype=float)
    total = values.sum()
    return float(total * total / (len(values) * np.dot(values, values))) if total > 0 else None


def collect(report, captures, authors, family_name):
    rows = []
    for saved_font, capture in zip(report['fonts'], captures):
        if capture['family'] != saved_font['family'] or capture['upm'] != saved_font.get('upm', capture['upm']):
            raise ValueError('Capture/report mismatch')
        for master, captured in zip(saved_font['masters'], capture['masters']):
            masks = {item['pair']: item for item in captured['pairs']}
            for item in master['rows']:
                pair = item['pair']
                key = (saved_font['sample_label'] if family_name == 'sample_label' else saved_font['family'],
                       master['name'], pair)
                author = authors.get(key)
                if author is None or author['author'] == 0:
                    continue
                pred = prediction(author, 89)
                shift = round(pred * 80 / 1000)
                h = extent(masks[pair], shift)
                if h is not None:
                    rows.append({'family': author['family'], 'pair': pair, 'author': author['author'],
                                 'pred': pred, 'effective_height': h})
    return rows


def fit(train, with_height):
    x = np.asarray([[1., r['pred']] + ([r['effective_height']] if with_height else []) for r in train])
    y = np.asarray([r['author'] for r in train])
    return np.linalg.lstsq(x, y, rcond=None)[0]


def error(test, coefficients, with_height):
    return statistics.mean(abs(float(np.dot(coefficients,
        [1., r['pred']] + ([r['effective_height']] if with_height else []))) - r['author'])
        for r in test)


def summarize(rows):
    by_pair = {}
    for pair in sorted({r['pair'] for r in rows}):
        group = [r for r in rows if r['pair'] == pair]
        if len(group) < 5:
            continue
        rho = spearmanr([r['effective_height'] for r in group],
                        [r['pred'] - r['author'] for r in group]).statistic
        by_pair[pair] = {'n': len(group), 'median_effective_height': statistics.median(r['effective_height'] for r in group),
                         'spearman_height_signed_error': float(rho)}
    return by_pair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, _ = load_cohorts(root, args.font_dir)
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    captures = [json.loads((args.data_dir / f'optikern-native46-aa-{i:02d}.json').read_text())
                for i in range(len(native['fonts']))]
    author46 = {(r['font'], m['name'], r['pair']): r
                for f, m in ((f, m) for f in native['fonts'] for m in f['masters'])
                for r in cohorts['frozen46_native_eight_pairs'] if r['font'] == f['sample_label']}
    rows46 = collect(native, captures, author46, 'sample_label')
    authored = json.loads((root / 'native-coverage-authored-aa.json').read_text())
    authored_fonts = [f for f in authored['fonts'] if f['family'] in ('Founder', 'Startup', 'Taler')]
    source_captures = [json.loads((args.data_dir / f'optikern-native-{f["family"]}-coverage-aa.json').read_text())
                       for f in authored_fonts]
    source_lookup = {(r['family'], r['font'].split('-', 1)[1], r['pair']): r
                     for r in cohorts['authored9_native_subset']}
    source_rows = collect({'fonts': authored_fonts}, source_captures, source_lookup, 'family')
    families = sorted({r['family'] for r in rows46})
    folds = []
    for family in families:
        train = [r for r in rows46 if r['family'] != family]
        test = [r for r in rows46 if r['family'] == family]
        folds.append({'family': family, 'n': len(test), 'raw_mae': statistics.mean(abs(r['pred'] - r['author']) for r in test),
                      'size_only_mae': error(test, fit(train, False), False),
                      'with_height_mae': error(test, fit(train, True), True)})
    base = fit(rows46, False)
    candidate = fit(rows46, True)
    result = {'feature': 'effective vertical height (sum I)^2 / (N sum I^2) at 89% predicted placement',
              'native46': {'rows': len(rows46), 'families': len(families), 'pairs': summarize(rows46),
                           'folds': folds,
                           'family_balanced_size_only_mae': statistics.mean(f['size_only_mae'] for f in folds),
                           'family_balanced_with_height_mae': statistics.mean(f['with_height_mae'] for f in folds)},
              'authored9_native': {'rows': len(source_rows), 'pairs': summarize(source_rows),
                                   'raw_mae': statistics.mean(abs(r['pred'] - r['author']) for r in source_rows),
                                   'size_only_mae': error(source_rows, base, False),
                                   'with_height_mae': error(source_rows, candidate, True)},
              'limits': ['Already inspected font families; exploratory transfer only.',
                         'Fitted linear coefficients use author kerning and are not a product model.',
                         'Recorded zero pairs excluded; this tests relative values, not the zero decision.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print(result['native46']['rows'], result['native46']['family_balanced_size_only_mae'],
          result['native46']['family_balanced_with_height_mae'])
    print(result['authored9_native'])


if __name__ == '__main__':
    main()
