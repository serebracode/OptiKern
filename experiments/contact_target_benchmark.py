"""Research-only shape-conditioned target from near-contact extent."""

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import uharfbuzz as hb
from PIL import ImageFont

from experiments.compare_strength_corpora import load_cohorts, prediction
from experiments.font_benchmark import render_pair
from experiments.nearest_contact_corpus import contact
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config, NoSafePlacementError, PairModel
from optikern.strength import quantize_kerning


EXPONENT = .1  # Exploratory, chosen after the AV/AT diagnostic; not validated.
STRENGTH = 89


def one_capture(capture, report, authors, label):
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    rows = []
    for master, saved in zip(capture['masters'], report['masters']):
        items = {x['pair']: x for x in master['pairs']}
        refs = {}
        for key in ('HH', 'nn'):
            item = items[key]
            measured = CoveragePairModel(*item['coverage']['8'], item['band'], (0,), cfg).measure(0)
            refs[key] = (measured, contact(item, 0)['near_contact_per_body_height'])
        for entry in saved['rows']:
            pair = entry['pair']
            author = authors.get((label, master['name'], pair))
            if author is None:
                continue
            item = items[pair]
            ref, ref_extent = refs['nn' if pair.islower() else 'HH']
            measured = contact(item, 0)
            if measured is None or measured['near_contact_per_body_height'] <= 0:
                continue
            extent = measured['near_contact_per_body_height']
            factor = (extent / ref_extent) ** EXPONENT
            model = CoveragePairModel(*item['coverage']['8'], item['band'], range(-19, 13), cfg)
            try:
                fit = model.fit_units(replace(ref, energy=ref.energy * factor), capture['upm'] / 80)
            except NoSafePlacementError:
                continue
            candidate = quantize_kerning(fit['value'] * STRENGTH / 100) * 1000 / capture['upm']
            baseline = prediction(author, STRENGTH)
            rows.append({'font': label, 'master': master['name'], 'family': author['family'],
                         'pair': pair, 'author': author['author'], 'baseline': baseline,
                         'candidate': candidate, 'factor': factor})
    return rows


def summarize(rows):
    def metric(data):
        return {'n': len(data), 'baseline_mae': statistics.mean(abs(r['baseline'] - r['author']) for r in data),
                'candidate_mae': statistics.mean(abs(r['candidate'] - r['author']) for r in data),
                'mean_factor': statistics.mean(r['factor'] for r in data)} if data else None
    by_family = defaultdict(list)
    by_pair = defaultdict(list)
    for row in rows:
        by_family[row['family']].append(row)
        by_pair[row['pair']].append(row)
    nonzero = [r for r in rows if r['author'] != 0]
    zero = [r for r in rows if r['author'] == 0]
    return {'all': metric(rows), 'nonzero': metric(nonzero), 'zero': metric(zero),
            'families': {k: metric(v) for k, v in sorted(by_family.items())},
            'pairs': {k: metric(v) for k, v in sorted(by_pair.items())},
            'families_better': sum(metric(v)['candidate_mae'] < metric(v)['baseline_mae'] for v in by_family.values()),
            'families_worse': sum(metric(v)['candidate_mae'] > metric(v)['baseline_mae'] for v in by_family.values())}


def holdout_rows(root, data_dir):
    manifest = json.loads((root / 'holdout8-manifest.json').read_text())
    saved_report = json.loads((root / 'holdout8-attention-results.json').read_text())
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    output = []
    added_pairs = []
    for saved, report in zip(manifest['fonts'], saved_report['fonts']):
        path = data_dir / 'optikern-holdout2026' / saved['file']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != saved['sha256']:
            raise ValueError('Holdout source hash mismatch')
        face = hb.Face(data)
        font = hb.Font(face)
        font.scale = (face.upem, face.upem)
        raster = ImageFont.truetype(str(path), 80, layout_engine=ImageFont.Layout.BASIC)
        def advance(text, kern=False):
            buffer = hb.Buffer()
            buffer.add_str(text)
            buffer.guess_segment_properties()
            hb.shape(font, buffer, {'kern': kern, 'liga': False, 'clig': False})
            return sum(p.x_advance for p in buffer.glyph_positions)
        def render(pair):
            return render_pair(raster, pair, 80,
                               advance=advance(pair[0]) * 80 / face.upem, raqm=False)
        refs = {}
        for key in ('HH', 'nn'):
            masks, band = render(key)
            ref = PairModel(*masks, band, (0,), cfg).measure(0)
            ext = contact({'coverage': {'8': masks}, 'band': band}, 0)['near_contact_per_body_height']
            refs[key] = (ref, ext)
        for item in report['rows']:
            pair = item['pair']
            masks, band = render(pair)
            measured = contact({'coverage': {'8': masks}, 'band': band}, 0)
            if measured is None or measured['near_contact_per_body_height'] <= 0:
                continue
            ref, ref_extent = refs['nn' if pair.islower() else 'HH']
            factor = (measured['near_contact_per_body_height'] / ref_extent) ** EXPONENT
            model = PairModel(*masks, band, range(-19, 13), cfg)
            try:
                shift, _, _ = model.fit(replace(ref, energy=ref.energy * factor))
            except NoSafePlacementError:
                continue
            value = quantize_kerning(shift * face.upem / 80 * STRENGTH / 100) * 1000 / face.upem
            output.append({'font': saved['family'] + '-' + str(saved['weight']),
                           'family': saved['family'], 'pair': pair, 'author': item['author'],
                           'baseline': item['predictions']['baseline']['strengths'][str(STRENGTH)],
                           'candidate': value, 'factor': factor})
        # AT/TA were absent from the original holdout inventory. Score them
        # separately so the pair that motivated this hypothesis is visible.
        for pair in ('AT', 'TA'):
            masks, band = render(pair)
            measured = contact({'coverage': {'8': masks}, 'band': band}, 0)
            if measured is None or measured['near_contact_per_body_height'] <= 0:
                continue
            ref, ref_extent = refs['HH']
            factor = (measured['near_contact_per_body_height'] / ref_extent) ** EXPONENT
            model = PairModel(*masks, band, range(-19, 13), cfg)
            try:
                base_shift, _, _ = model.fit(ref)
                shift, _, _ = model.fit(replace(ref, energy=ref.energy * factor))
            except NoSafePlacementError:
                continue
            def scaled(value):
                return quantize_kerning(value * face.upem / 80 * STRENGTH / 100) * 1000 / face.upem
            added_pairs.append({'font': saved['family'] + '-' + str(saved['weight']),
                                'family': saved['family'], 'pair': pair,
                                'author': (advance(pair, True) - advance(pair, False))
                                * 1000 / face.upem,
                                'baseline': scaled(base_shift), 'candidate': scaled(shift),
                                'factor': factor})
        print('holdout', saved['family'], saved['weight'], flush=True)
    return output, added_pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, _ = load_cohorts(root, args.font_dir)
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    authors46 = {(r['font'], master['name'], r['pair']): r
                 for font in native['fonts'] for master in font['masters']
                 for r in cohorts['frozen46_native_eight_pairs'] if r['font'] == font['sample_label']}
    rows46 = []
    for i, saved in enumerate(native['fonts']):
        capture = json.loads((args.data_dir / f'optikern-native46-aa-{i:02d}.json').read_text())
        if capture['family'] != saved['family']:
            raise ValueError('Capture/report mismatch')
        rows46.extend(one_capture(capture, saved, authors46, saved['sample_label']))
        if i % 10 == 9:
            print('native', i + 1, 'of', len(native['fonts']), flush=True)
    authored_report = json.loads((root / 'native-coverage-authored-aa.json').read_text())
    authors_source = {(r['family'], r['font'].split('-', 1)[1], r['pair']): r
                      for r in cohorts['authored9_native_subset']}
    source_rows = []
    for saved in authored_report['fonts']:
        family = saved['family']
        if family not in ('Founder', 'Startup', 'Taler'):
            continue
        capture = json.loads((args.data_dir / f'optikern-native-{family}-coverage-aa.json').read_text())
        source_rows.extend(one_capture(capture, saved, authors_source, family))
    holdout, added_pairs = holdout_rows(root, args.data_dir)
    result = {'exponent': EXPONENT, 'strength': STRENGTH,
              'target': 'reference energy * (pair near-contact extent / reference extent)^exponent',
              'native46': summarize(rows46), 'authored9_native': summarize(source_rows),
              'compiled_holdout8': summarize(holdout),
              'compiled_holdout8_added_AT_TA': summarize(added_pairs),
              'limits': ['Exploratory exponent informed by AV/AT development data; no independent validation.',
                         'Near-contact extent uses raster boundary and fixed 2 px tolerance.',
                         'No glyph-name branches or source font mutation.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for key in ('native46', 'authored9_native', 'compiled_holdout8',
                'compiled_holdout8_added_AT_TA'):
        x = result[key]
        print(key, x['all'], 'nonzero', x['nonzero'], 'families better/worse',
              x['families_better'], x['families_worse'])


if __name__ == '__main__':
    main()
