"""Test a simple automatic zero decision against saved author kerning.

This is a rejected-candidate check, not a production policy. The candidate
uses only raw correction magnitude and a fixed 70% blend. Its threshold is
selected on the development 46 corpus, then transferred without refitting.
"""

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

from experiments.compare_strength_corpora import load_cohorts, prediction


STRENGTH = 70
THRESHOLDS = tuple(range(0, 151, 5))


def predicted(row, threshold):
    raw_per_1000 = row['raw'] * 1000 / row['upm']
    return 0. if abs(raw_per_1000) < threshold else prediction(row, STRENGTH)


def mae(rows, threshold):
    return statistics.mean(abs(predicted(r, threshold) - r['author']) for r in rows)


def score(rows, threshold):
    nonzero = [r for r in rows if r['author'] != 0]
    zero = [r for r in rows if r['author'] == 0]
    return {'rows': len(rows), 'nonzero_rows': len(nonzero),
            'all_mae': mae(rows, threshold),
            'nonzero_mae': mae(nonzero, threshold),
            'zero_mae': mae(zero, threshold),
            'nonzero_predicted_zero': sum(predicted(r, threshold) == 0 for r in nonzero),
            'nonzero_newly_suppressed': sum(predicted(r, 0) != 0 and predicted(r, threshold) == 0
                                            for r in nonzero),
            'zero_given_nonzero': sum(predicted(r, threshold) != 0 for r in zero)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, parity = load_cohorts(root, args.font_dir)
    train = cohorts['frozen46_full_binary']
    threshold = min(THRESHOLDS, key=lambda t: (mae(train, t), t))
    by_family = defaultdict(list)
    for row in train:
        by_family[row['family']].append(row)
    folds = []
    for family, test in sorted(by_family.items()):
        other = [r for r in train if r['family'] != family]
        chosen = min(THRESHOLDS, key=lambda t: (mae(other, t), t))
        folds.append({'family': family, 'threshold': chosen, 'baseline_mae': mae(test, 0),
                      'gate_mae': mae(test, chosen)})
    result = {'candidate': 'zero if absolute raw correction below threshold',
              'strength': STRENGTH, 'threshold_units_per_1000': threshold,
              'threshold_grid': THRESHOLDS,
              'author_overlap_parity': parity,
              'family_held_out_development': {'folds': folds,
                  'baseline_balanced_mae': statistics.mean(f['baseline_mae'] for f in folds),
                  'gate_balanced_mae': statistics.mean(f['gate_mae'] for f in folds),
                  'families_better': sum(f['gate_mae'] < f['baseline_mae'] for f in folds),
                  'families_worse': sum(f['gate_mae'] > f['baseline_mae'] for f in folds)},
              'cohorts': {name: {'no_gate': score(rows, 0), 'gate': score(rows, threshold)}
                          for name, rows in cohorts.items()},
              'limits': ['The threshold was selected on development author tables, not a perceptual experiment.',
                         'The other cohorts have already been inspected in this research; transfer is not fresh blind validation.',
                         'Author zero may mean missing records, not an approved no-kerning decision.',
                         'The eight-pair/native subsets are not comparable to full inventories.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print('threshold', threshold, 'family-held-out', result['family_held_out_development']['families_better'],
          'better', result['family_held_out_development']['families_worse'], 'worse')
    for name, value in result['cohorts'].items():
        print(name, 'MAE', round(value['no_gate']['all_mae'], 2), '→', round(value['gate']['all_mae'], 2),
              'nonzero predicted zero', value['gate']['nonzero_predicted_zero'], '/', value['gate']['nonzero_rows'])


if __name__ == '__main__':
    main()
