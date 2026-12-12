"""E25 gate ablation with matched intervention rates and fixed mean-gap values.

Thresholds for the comparator gates use only training families. The author
values are used for evaluation, never threshold fitting. All three gates use
the same quantized mean-gap correction at strength 38%.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from optikern.strength import quantize_kerning

FIELD_GATE = 37.5
STRENGTH = 38
CONTROLS = {'HH', 'nn', 'НН'}


def load(baseline, isotropic, manifest, holdout=False):
    base = json.loads(Path(baseline).read_text())['fonts']
    computed = json.loads(Path(isotropic).read_text())['fonts']
    sources = json.loads(Path(manifest).read_text())
    if holdout:
        eligible = {f['family'] + '-' + str(f['weight']): f for f in sources['fonts']}
    else:
        eligible = {f['historical_label']: f for f in sources if f['role'] == 'proportional'}
    by_hash = {f['sha256']: f for f in computed}
    rows = []
    for font in base:
        source = eligible.get(font['label'])
        if source is None:
            continue
        if font['sha256'] != source['sha256']:
            raise ValueError('Source hash mismatch: ' + font['label'])
        other = by_hash[font['sha256']]
        if source['file'] != other['file']:
            raise ValueError('Source file mismatch: ' + font['label'])
        pair_rows = {r['pair']: r for r in other['rows']}
        for r in font['rows']:
            if r['pair'] in CONTROLS:
                continue
            measured = pair_rows[r['pair']]
            score = measured['isotropic_movement2']
            if score is None or r['field'] is None or r['mean_gap'] is None:
                raise ValueError('Undefined comparator: ' + font['label'] + ' ' + r['pair'])
            predicted = quantize_kerning(r['mean_gap'] * STRENGTH / 100 * font['upm'] / 1000) * 1000 / font['upm']
            rows.append({'family': source['family'] if holdout else source['family_key'],
                         'label': font['label'], 'pair': r['pair'], 'author': r['author'],
                         'prediction': predicted, 'field': r['field'],
                         'isotropic': score, 'mean_gap': r['mean_gap']})
    return rows


def active(row, method, threshold):
    return abs(row[method]) >= threshold and row[method] != 0


def matched_threshold(train, method):
    desired = sum(active(r, 'field', FIELD_GATE) for r in train)
    scores = sorted({abs(r[method]) for r in train if r[method] != 0})
    options = scores + ([scores[-1] + 1] if scores else [1])
    # Prefer the less permissive gate at an unavoidable tie.
    return min(options, key=lambda t: (abs(sum(active(r, method, t) for r in train) - desired), -t))


def score(rows, thresholds):
    out = {'count': len(rows), 'author_nonzero': sum(r['author'] != 0 for r in rows)}
    for method, threshold in thresholds.items():
        errors = defaultdict(list)
        passes = defaultdict(int)
        for r in rows:
            included = active(r, method, threshold)
            value = r['prediction'] if included else 0
            part = 'nonzero' if r['author'] else 'zero'
            error = abs(value - r['author'])
            errors['all'].append(error)
            errors[part].append(error)
            passes['all'] += included
            passes[part] += included
        out[method] = {'threshold': threshold, 'pass_count': dict(passes),
                       'mae': {name: sum(values) / len(values) if values else None
                               for name, values in errors.items()}}
    return out


def equal_count_score(rows):
    """Use exactly the field gate's number of selections, without author labels."""
    target = sum(active(r, 'field', FIELD_GATE) for r in rows)
    selected = {'field': {i for i, r in enumerate(rows) if active(r, 'field', FIELD_GATE)}}
    for method in ('isotropic', 'mean_gap'):
        ranking = sorted((i for i, r in enumerate(rows) if r[method] != 0),
            key=lambda i: (-abs(rows[i][method]), hashlib.sha256(
                (rows[i]['label'] + ':' + rows[i]['pair']).encode()).hexdigest()))
        selected[method] = set(ranking[:target])
    result = {'count': len(rows), 'pass_count': target}
    for method, indices in selected.items():
        parts = defaultdict(list)
        for i, row in enumerate(rows):
            predicted = row['prediction'] if i in indices else 0
            error = abs(predicted - row['author'])
            parts['all'].append(error)
            parts['nonzero' if row['author'] else 'zero'].append(error)
        result[method] = {part: sum(values) / len(values) if values else None
                          for part, values in parts.items()}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus', type=Path, default=Path('docs/research/naive-baseline46.json'))
    p.add_argument('--corpus-isotropic', type=Path, default=Path('docs/research/isotropic-movement2-46.json'))
    p.add_argument('--corpus-manifest', type=Path, default=Path('docs/benchmarks/corpus46-manifest.json'))
    p.add_argument('--holdout', type=Path, default=Path('docs/research/naive-baseline8.json'))
    p.add_argument('--holdout-isotropic', type=Path, default=Path('docs/research/isotropic-movement2-8.json'))
    p.add_argument('--holdout-manifest', type=Path, default=Path('docs/research/holdout8-manifest.json'))
    p.add_argument('--output', type=Path, default=Path('docs/research/gate-direction-ablation.json'))
    a = p.parse_args()
    corpus = load(a.corpus, a.corpus_isotropic, a.corpus_manifest)
    holdout = load(a.holdout, a.holdout_isotropic, a.holdout_manifest, True)
    families = sorted({r['family'] for r in corpus})
    folds = []
    pooled = {method: [] for method in ('field', 'isotropic', 'mean_gap')}
    for family in families:
        train = [r for r in corpus if r['family'] != family]
        test = [r for r in corpus if r['family'] == family]
        thresholds = {'field': FIELD_GATE, **{m: matched_threshold(train, m)
                       for m in ('isotropic', 'mean_gap')}}
        folds.append({'family': family, **score(test, thresholds)})
        for r in test:
            for method, threshold in thresholds.items():
                value = r['prediction'] if active(r, method, threshold) else 0
                pooled[method].append({'error': abs(value - r['author']),
                                       'pass': active(r, method, threshold),
                                       'author_nonzero': r['author'] != 0})
    pooled_scores = {}
    for method, values in pooled.items():
        parts = {'all': values,
                 'nonzero': [v for v in values if v['author_nonzero']],
                 'zero': [v for v in values if not v['author_nonzero']]}
        pooled_scores[method] = {'count': len(values), 'pass_count': sum(v['pass'] for v in values),
            'mae': {part: sum(v['error'] for v in selected) / len(selected) if selected else None
                    for part, selected in parts.items()}}
    full_thresholds = {'field': FIELD_GATE, **{m: matched_threshold(corpus, m)
                       for m in ('isotropic', 'mean_gap')}}
    equal_folds = [{'family': family, **equal_count_score(
        [r for r in corpus if r['family'] == family])} for family in families]
    equal_summary = {method: {
        'pooled_all_mae': sum(f['count'] * f[method]['all'] for f in equal_folds) / len(corpus),
        'family_mean_all_mae': sum(f[method]['all'] for f in equal_folds) / len(equal_folds)}
        for method in ('field', 'isotropic', 'mean_gap')}
    result = {'protocol': {'field_threshold': FIELD_GATE, 'mean_gap_strength': STRENGTH,
              'threshold_selection': 'match field pass count on training families; no author labels',
              'equal_count_control': 'rank by absolute score on evaluation family; ties by stable hash; no author labels',
              'zero_kerning_caveat': 'author zero can be a missing pair or class cell'},
              'corpus_family_held_out_pooled': pooled_scores, 'corpus_folds': folds,
              'corpus_equal_count_folds': equal_folds,
              'corpus_equal_count_summary': equal_summary,
              'full_corpus_thresholds': full_thresholds,
              'corpus_full': score(corpus, full_thresholds),
              'holdout_transfer': score(holdout, full_thresholds),
              'holdout_equal_count': equal_count_score(holdout)}
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('corpus_family_held_out_pooled',
                                             'full_corpus_thresholds', 'holdout_transfer',
                                             'holdout_equal_count')}, indent=2))


if __name__ == '__main__':
    main()
