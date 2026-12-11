"""Compare authored AV/AT kerning and final facing gaps across font sources."""

import argparse
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import ImageFont

from experiments.compare_strength_corpora import load_cohorts, prediction
from experiments.font_benchmark import render_pair
from optikern.coverage_field import CoveragePairModel
from optikern.directional_field import Config, PairModel


def median_gap(masks, band):
    left, right = (np.asarray(mask) > 0 for mask in masks)
    rows = np.arange(left.shape[0])
    present = ((rows >= band[0]) & (rows < band[1])
               & left.any(axis=1) & right.any(axis=1))
    if not present.any():
        raise ValueError('No two-sided body rows')
    left_edge = left.shape[1] - 1 - left[:, ::-1].argmax(axis=1)
    right_edge = right.argmax(axis=1)
    return float(np.median((right_edge - left_edge - 1)[present]))


def row(label, source, masks, band, author, model=None, energy_ratio=None):
    gap = median_gap(masks, band)
    return {'font': label, 'source': source, 'pair': author['pair'],
            'author_kern_per_1000': author['author'],
            'model_kern_per_1000': model,
            'author_energy_ratio_to_HH': energy_ratio,
            'zero_gap_px': gap,
            'author_final_gap_px': gap + author['author'] * .08,
            'model_final_gap_px': None if model is None else gap + model * .08}


def summarize(rows):
    by_font = {}
    for r in rows:
        by_font.setdefault(r['font'], {})[r['pair']] = r
    output = []
    for label, pairs in by_font.items():
        av, at = pairs['AV'], pairs['AT']
        output.append({'font': label, 'author_AV': av['author_kern_per_1000'],
                       'author_AT': at['author_kern_per_1000'],
                       'model_AV': av['model_kern_per_1000'],
                       'model_AT': at['model_kern_per_1000'],
                       'author_energy_AV': av['author_energy_ratio_to_HH'],
                       'author_energy_AT': at['author_energy_ratio_to_HH'],
                       'zero_AT_minus_AV_px': at['zero_gap_px'] - av['zero_gap_px'],
                       'author_AT_minus_AV_px': at['author_final_gap_px'] - av['author_final_gap_px'],
                       'model_AT_minus_AV_px': (None if av['model_final_gap_px'] is None else
                                                at['model_final_gap_px'] - av['model_final_gap_px'])})
    author_delta = [r['author_AT_minus_AV_px'] for r in output]
    model_delta = [r['model_AT_minus_AV_px'] for r in output if r['model_AT_minus_AV_px'] is not None]
    energy = [r for r in output if r['author_energy_AV'] is not None and r['author_energy_AT'] is not None]
    return {'styles': len(output),
            'author_AT_kern_more_negative': sum(r['author_AT'] < r['author_AV'] for r in output),
            'author_AV_kern_more_negative': sum(r['author_AT'] > r['author_AV'] for r in output),
            'author_equal_kern': sum(r['author_AT'] == r['author_AV'] for r in output),
            'author_AT_final_gap_wider': sum(v > 0 for v in author_delta),
            'author_median_gap_delta_px': statistics.median(author_delta),
            'model_AT_final_gap_wider': sum(v > 0 for v in model_delta) if model_delta else None,
            'model_median_gap_delta_px': statistics.median(model_delta) if model_delta else None,
            'model_gap_delta_below_author': sum(r['model_AT_minus_AV_px'] < r['author_AT_minus_AV_px']
                                                 for r in output if r['model_AT_minus_AV_px'] is not None),
            'author_AT_energy_below_AV': sum(r['author_energy_AT'] < r['author_energy_AV'] for r in energy),
            'author_median_AV_energy_ratio': statistics.median(r['author_energy_AV'] for r in energy),
            'author_median_AT_energy_ratio': statistics.median(r['author_energy_AT'] for r in energy),
            'rows': output}


def advance(font, text, kern):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {'kern': kern, 'liga': False, 'clig': False})
    return sum(p.x_advance for p in buffer.glyph_positions)


def measured_energy(masks, band, reference, author, coverage=True):
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    model_class = CoveragePairModel if coverage else PairModel
    model = model_class(*masks, band, range(-19, 13), cfg)
    # Author values have already been normalized to 1000 UPM.
    position = author * 80 / 1000
    metrics = model.fractional_measure(position) if coverage else model.measure(round(position))
    return None if metrics is None else float(metrics.energy / reference.energy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, _ = load_cohorts(root, args.data_dir / 'optikern-corpus46')
    source46 = json.loads((root / 'native-coverage46-antialias.json').read_text())
    modes = {f['name']: f['mode'] for f in json.loads((root / 'equidistant-attention46.json').read_text())['fonts']}
    authored46 = {(r['font'], r['pair']): r for r in cohorts['frozen46_native_eight_pairs']}
    open_rows = []
    for i, saved in enumerate(source46['fonts']):
        label = saved['sample_label']
        if modes[label] != 'proportional':
            continue
        capture = json.loads((args.data_dir / f'optikern-native46-aa-{i:02d}.json').read_text())
        if capture['family'] != saved['family']:
            raise ValueError('Native capture/report mismatch')
        items = {x['pair']: x for x in capture['masters'][0]['pairs']}
        cfg = Config(sigmas=(5., 10.), movement_weight=2.)
        hh = items['HH']
        reference = CoveragePairModel(*hh['coverage']['8'], hh['band'], (0,), cfg).measure(0)
        for pair in ('AV', 'AT'):
            item = items[pair]
            author = authored46[(label, pair)]
            open_rows.append(row(label, 'native46', item['coverage']['8'], item['band'],
                                 author, prediction(author, 89),
                                 measured_energy(item['coverage']['8'], item['band'], reference,
                                                 author['author'])))
    source_rows = []
    authored = {(r['font'], r['pair']): r for r in cohorts['authored9_native_subset']}
    for family in ('Founder', 'Startup', 'Taler'):
        capture = json.loads((args.data_dir / f'optikern-native-{family}-coverage-aa.json').read_text())
        for master in capture['masters']:
            items = {x['pair']: x for x in master['pairs']}
            cfg = Config(sigmas=(5., 10.), movement_weight=2.)
            hh = items['HH']
            reference = CoveragePairModel(*hh['coverage']['8'], hh['band'], (0,), cfg).measure(0)
            label = family + '-' + master['name']
            for pair in ('AV', 'AT'):
                item = items[pair]
                author = authored[(label, pair)]
                source_rows.append(row(label, 'authored9', item['coverage']['8'], item['band'],
                                       author, prediction(author, 89),
                                       measured_energy(item['coverage']['8'], item['band'], reference,
                                                       author['author'])))
    holdout = json.loads((root / 'holdout8-manifest.json').read_text())
    holdout_rows = []
    for saved in holdout['fonts']:
        path = args.data_dir / 'optikern-holdout2026' / saved['file']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != saved['sha256']:
            raise ValueError('Holdout source hash mismatch')
        face = hb.Face(data)
        font = hb.Font(face)
        font.scale = (face.upem, face.upem)
        raster = ImageFont.truetype(str(path), 80, layout_engine=ImageFont.Layout.BASIC)
        label = saved['family'] + '-' + str(saved['weight'])
        hh_masks, hh_band = render_pair(raster, 'HH', 80,
                                        advance=advance(font, 'H', False) * 80 / face.upem,
                                        raqm=False)
        cfg = Config(sigmas=(5., 10.), movement_weight=2.)
        reference = PairModel(*hh_masks, hh_band, (0,), cfg).measure(0)
        for pair in ('AV', 'AT'):
            masks, band = render_pair(raster, pair, 80,
                                      advance=advance(font, pair[0], False) * 80 / face.upem,
                                      raqm=False)
            author = (advance(font, pair, True) - advance(font, pair, False)) * 1000 / face.upem
            holdout_rows.append(row(label, 'compiled_holdout8', masks, band,
                                    {'pair': pair, 'author': author},
                                    energy_ratio=measured_energy(masks, band, reference, author,
                                                                 coverage=False)))
    charot = json.loads((args.data_dir / 'optikern-native-Charot-coverage-aa.json').read_text())
    charot_items = {x['pair']: x for x in charot['masters'][0]['pairs']}
    cfg = Config(sigmas=(5., 10.), movement_weight=2.)
    hh = charot_items['HH']
    reference = CoveragePairModel(*hh['coverage']['8'], hh['band'], (0,), cfg).measure(0)
    charot_rows = [row('Charot-Regular', 'designer-preference', charot_items[pair]['coverage']['8'],
                       charot_items[pair]['band'], {'pair': pair, 'author': author}, model,
                       measured_energy(charot_items[pair]['coverage']['8'], charot_items[pair]['band'],
                                       reference, author))
                   for pair, author, model in (('AV', -100, -78), ('AT', -110, -134))]
    result = {'native46': summarize(open_rows), 'authored9': summarize(source_rows),
              'compiled_holdout8': summarize(holdout_rows), 'charot_preference': summarize(charot_rows),
              'definition': 'Median horizontal white corridor in rows with both outlines inside the reference band, 80 px/em raster',
              'limits': ['This is a facing-envelope geometry diagnostic, not a perceptual loss.',
                         'The holdout8 AV/AT values were computed after earlier research inspected these fonts.',
                         'Author zero may mean missing kern data.',
                         'Charot author values are a recorded designer preference, not a source kern table.']}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for name in ('native46', 'authored9', 'compiled_holdout8', 'charot_preference'):
        summary = result[name]
        print(name, summary['styles'], 'author AT wider', summary['author_AT_final_gap_wider'],
              'model AT wider', summary['model_AT_final_gap_wider'])


if __name__ == '__main__':
    main()
