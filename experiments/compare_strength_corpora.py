"""Read-only author-kerning comparison across frozen OptiKern cohorts.

Use the stored predictions; do not refit a field model or tune production
Strength from these already inspected fonts. Only the native 46-pair subset
needs its hash-pinned public font binaries to reconstruct author kerning.
"""

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

import uharfbuzz as hb

from optikern.strength import quantize_kerning


STRENGTHS = (0, 35, 50, 60, 70, 80, 89, 100)
REFERENCES = {'HH', 'nn', 'НН'}


def record(family, font, pair, author, raw, upm):
    return {'family': family, 'font': font, 'pair': pair,
            'author': float(author), 'raw': float(raw), 'upm': float(upm)}


def prediction(row, strength):
    return quantize_kerning(row['raw'] * strength / 100) * 1000 / row['upm']


def compiled_author(font, pair, upm):
    def advance(kern):
        buffer = hb.Buffer()
        buffer.add_str(pair)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {'kern': kern, 'liga': False, 'clig': False})
        return sum(item.x_advance for item in buffer.glyph_positions)
    return (advance(True) - advance(False)) * 1000 / upm


def load_cohorts(root, font_dir):
    development = json.loads((root / 'equidistant-attention46.json').read_text())
    holdout = json.loads((root / 'holdout8-attention-results.json').read_text())
    authored = json.loads((root / 'authored-reference-ablation.json').read_text())
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    native_authored = json.loads((root / 'native-coverage-authored-aa.json').read_text())
    manifest = json.loads((root.parent / 'benchmarks/corpus46-manifest.json').read_text())
    manifest = {item['historical_label']: item for item in manifest}
    dev_fonts = {item['name']: item for item in development['fonts']}

    all46 = [record(f['family'], f['name'], r['pair'], r['author'],
                    r['old']['raw'] * f['upm'] / 1000, f['upm'])
             for f in development['fonts'] if f['mode'] == 'proportional'
             for r in f['rows'] if r['pair'] not in REFERENCES]
    unseen8 = [record(f['family'], f['family'] + '-' + str(f['weight']),
                      r['pair'], r['author'],
                      r['predictions']['baseline']['raw'] * f['upm'] / 1000, f['upm'])
               for f in holdout['fonts'] for r in f['rows']]
    source9 = [record(m['family'], m['family'] + '-' + m['master'], r['pair'],
                      r['author'], r['prediction']['zero']['raw'], 1000)
               for m in authored['masters'] for r in m['rows']]

    native46 = []
    author_parity = []
    for f in native['fonts']:
        label = f['sample_label']
        entry = manifest[label]
        path = font_dir / entry['file']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError('Frozen binary hash changed: ' + label)
        face = hb.Face(data)
        if face.upem != f['upm']:
            raise ValueError('UPM mismatch: ' + label)
        font = hb.Font(face)
        font.scale = (face.upem, face.upem)
        saved = {r['pair']: r['author'] for r in dev_fonts[label]['rows']}
        for master in f['masters']:
            for r in master['rows']:
                pair = r['pair']
                author = compiled_author(font, pair, face.upem)
                if pair in saved:
                    author_parity.append(abs(author - saved[pair]))
                if dev_fonts[label]['mode'] == 'proportional':
                    native46.append(record(dev_fonts[label]['family'], label, pair,
                                           author, r['prediction']['8']['refined'], f['upm']))
    if not author_parity or max(author_parity) > .01:
        raise ValueError('Author reconstruction disagrees with saved report')

    audits = {family: json.loads((root / (family.lower() + '-source-audit.json')).read_text())
              for family in ('Founder', 'Startup', 'Taler')}
    source_native = []
    for f in native_authored['fonts']:
        family = f['family']
        if family not in audits:
            continue
        for m in f['masters']:
            audited = next(a for a in audits[family]['masters'] if a['name'] == m['name'])
            authors = {r['pair']: r['value'] for r in audited['pairs']}
            source_native.extend(record(family, family + '-' + m['name'], r['pair'],
                                        authors[r['pair']], r['prediction']['8']['refined'], 1000)
                                 for r in m['rows'])
    return {
        'frozen46_full_binary': all46,
        'frozen46_native_eight_pairs': native46,
        'independent8_binary': unseen8,
        'authored9_binary': source9,
        'authored9_native_subset': source_native,
    }, {'native46_author_overlap': len(author_parity),
        'native46_author_max_difference': max(author_parity)}


def summary(rows):
    nonzero = [r for r in rows if r['author'] != 0]
    zero = [r for r in rows if r['author'] == 0]
    def mae(data, strength):
        return statistics.mean(abs(prediction(r, strength) - r['author']) for r in data) if data else None
    per_strength = {}
    for strength in STRENGTHS:
        by_family = defaultdict(list)
        for r in rows:
            by_family[r['family']].append(r)
        errors = [abs(prediction(r, strength) - r['author']) for r in nonzero]
        per_strength[str(strength)] = {
            'all_mae': mae(rows, strength),
            'nonzero_mae': mae(nonzero, strength),
            'zero_mae': mae(zero, strength),
            'family_balanced_mae': statistics.mean(mae(group, strength) for group in by_family.values()),
            'nonzero_within_10': sum(e <= 10 for e in errors),
            'nonzero_within_20': sum(e <= 20 for e in errors),
        }
    by_family = defaultdict(list)
    by_pair = defaultdict(list)
    for r in rows:
        by_family[r['family']].append(r)
        by_pair[r['pair']].append(r)
    def cell(data):
        nz = [r for r in data if r['author'] != 0]
        return {'rows': len(data), 'nonzero': len(nz),
                'all_mae_89': mae(data, 89), 'nonzero_mae_89': mae(nz, 89)}
    return {'rows': len(rows), 'nonzero_rows': len(nonzero), 'zero_rows': len(zero),
            'fonts': len({r['font'] for r in rows}), 'families': len(by_family),
            'strengths': per_strength,
            'descriptive_best_0_to_100': min(range(101), key=lambda s: mae(rows, s)),
            'descriptive_best_nonzero_0_to_100': min(range(101), key=lambda s: mae(nonzero, s)),
            'families_89': {k: cell(v) for k, v in sorted(by_family.items())},
            'pairs_89': {k: cell(v) for k, v in sorted(by_pair.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, parity = load_cohorts(root, args.font_dir)
    result = {'provenance': parity, 'strength_semantics': 'linear blend from zero; final font-unit integer rounding',
              'limits': ['Author kerning is an empirical reference, not perceptual truth.',
                         'Zero author values may mean missing records, not an approved zero.',
                         'Cohorts overlap in font families; descriptive minima are not independent tuning.',
                         'Native 46 covers eight selected pairs, not the full inventory.'],
              'cohorts': {name: summary(rows) for name, rows in cohorts.items()}}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for name, row in result['cohorts'].items():
        print(name, row['rows'], 'best descriptive', row['descriptive_best_0_to_100'],
              'MAE 35/70/89', *(round(row['strengths'][str(s)]['all_mae'], 2) for s in (35, 70, 89)))


if __name__ == '__main__':
    main()
