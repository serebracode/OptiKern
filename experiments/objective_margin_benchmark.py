"""Measure optical objective improvement from zero on native Glyphs captures."""

import argparse
import json
import statistics
from pathlib import Path

from scipy.stats import rankdata

from experiments.compare_strength_corpora import load_cohorts
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config


def auc(rows, key):
    positives = [r for r in rows if r['author'] != 0]
    negatives = [r for r in rows if r['author'] == 0]
    if not positives or not negatives:
        return None
    ranks = rankdata([r[key] for r in rows], method='average')
    positive_rank_sum = sum(rank for rank, row in zip(ranks, rows) if row['author'] != 0)
    return float((positive_rank_sum - len(positives) * (len(positives) + 1) / 2)
                 / (len(positives) * len(negatives)))


def measure(item, reference, raw, upm):
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    model = CoveragePairModel(*item['coverage']['8'], item['band'], range(-19, 13), cfg)
    zero = model.measure(0)
    position = raw * 80 / upm
    fitted = model.fractional_measure(position)
    if zero is None or fitted is None:
        return None
    zero_loss = model._objective(zero, reference, 0)
    fit_loss = model._objective(fitted, reference, position)
    improvement = zero_loss - fit_loss
    return {'zero_loss': zero_loss, 'fit_loss': fit_loss,
            'improvement': improvement,
            'relative_improvement': improvement / max(zero_loss, 1e-12),
            'absolute_raw': abs(raw * 1000 / upm)}


def rows_for_capture(capture, predictions, author_rows, name):
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    output = []
    for master, predicted in zip(capture['masters'], predictions['masters']):
        items = {r['pair']: r for r in master['pairs']}
        refs = {key: CoveragePairModel(*items[key]['coverage']['8'],
                                      items[key]['band'], (0,), cfg).measure(0)
                for key in ('HH', 'nn')}
        for saved in predicted['rows']:
            pair = saved['pair']
            truth = author_rows.get((name, master['name'], pair))
            if truth is None:
                continue
            refkey = 'nn' if pair.islower() else 'HH'
            raw = saved['prediction']['8']['refined']
            features = measure(items[pair], refs[refkey], raw, capture['upm'])
            if features is not None:
                output.append({'font': name, 'master': master['name'], 'pair': pair,
                               'author': truth['author'], **features})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, _ = load_cohorts(root, args.font_dir)
    all_authors = {(r['font'], r['pair']): r for r in cohorts['frozen46_native_eight_pairs']}
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    rows = []
    for index, predicted in enumerate(native['fonts']):
        capture = json.loads((args.data_dir / f'optikern-native46-aa-{index:02d}.json').read_text())
        if capture['family'] != predicted['family'] or capture['upm'] != predicted['upm']:
            raise ValueError('Native capture/report mismatch')
        authors = {(predicted['sample_label'], m['name'], pair): r
                   for m in predicted['masters'] for pair, r in
                   ((r['pair'], all_authors.get((predicted['sample_label'], r['pair'])))
                    for r in m['rows']) if r is not None}
        rows.extend(rows_for_capture(capture, predicted, authors, predicted['sample_label']))
        if index % 10 == 9:
            print('native', index + 1, 'of', len(native['fonts']), flush=True)
    source_authors = {(r['font'], r['pair']): r for r in cohorts['authored9_native_subset']}
    source_report = json.loads((root / 'native-coverage-authored-aa.json').read_text())
    source_rows = []
    for predicted in source_report['fonts']:
        family = predicted['family']
        if family not in ('Founder', 'Startup', 'Taler'):
            continue
        capture = json.loads((args.data_dir / f'optikern-native-{family}-coverage-aa.json').read_text())
        if capture['family'] != family:
            raise ValueError('Authored capture/report mismatch')
        authors = {(family, m['name'], r['pair']): source_authors[(family + '-' + m['name'], r['pair'])]
                   for m in predicted['masters'] for r in m['rows']}
        source_rows.extend(rows_for_capture(capture, predicted, authors, family))
    def summary(data):
        return {'rows': len(data), 'nonzero': int(sum(r['author'] != 0 for r in data)),
                'auc_improvement': auc(data, 'improvement'),
                'auc_relative_improvement': auc(data, 'relative_improvement'),
                'auc_absolute_raw': auc(data, 'absolute_raw'),
                'median_improvement_nonzero': float(statistics.median(r['improvement'] for r in data if r['author'] != 0)),
                'median_improvement_zero': float(statistics.median(r['improvement'] for r in data if r['author'] == 0)),
                'negative_improvement_count': int(sum(r['improvement'] < -1e-6 for r in data))}
    result = {'native46': summary(rows), 'authored9_native': summary(source_rows),
              'limits': ['Author zero may mean missing records.',
                         'These cohorts were previously inspected; this is descriptive, not new blind validation.',
                         'The objective improvement is not calibrated to a perceptual probability.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print(result)


if __name__ == '__main__':
    main()
