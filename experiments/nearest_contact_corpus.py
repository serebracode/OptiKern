"""Describe near-minimum contour contact on 46 native Glyphs captures.

This is a diagnostic association with saved author values, not a fitted
kerning rule. Private outline rasters remain outside the repository.
"""

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_erosion, distance_transform_edt
from scipy.stats import spearmanr

from experiments.compare_strength_corpora import load_cohorts, prediction


def shifted(mask, dx, pad=25):
    result = np.pad(np.asarray(mask, dtype=bool), pad)
    if abs(dx) >= pad:
        raise ValueError('Shift exceeds reserved canvas margin')
    if dx > 0:
        result[:, dx:] = result[:, :-dx].copy()
        result[:, :dx] = False
    elif dx < 0:
        result[:, :dx] = result[:, -dx:].copy()
        result[:, dx:] = False
    return result


def contact(item, shift):
    left = shifted(np.asarray(item['coverage']['8'][0]) > 0, 0)
    right = shifted(np.asarray(item['coverage']['8'][1]) > 0, shift)
    if np.any(left & right):
        return None
    da = distance_transform_edt(~left)
    db = distance_transform_edt(~right)
    minimum = float(da[right].min() - 1)
    ba = left & ~binary_erosion(left)
    bb = right & ~binary_erosion(right)
    count = (np.count_nonzero(ba & (db <= minimum + 3))
             + np.count_nonzero(bb & (da <= minimum + 3))) / 2
    return {'clearance_px': minimum,
            'near_contact_per_body_height': float(count / (item['band'][1] - item['band'][0]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--capture-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / 'docs/research'
    cohorts, parity = load_cohorts(root, args.font_dir)
    saved = {(r['font'], r['pair']): r for r in cohorts['frozen46_native_eight_pairs']}
    native = json.loads((root / 'native-coverage46-antialias.json').read_text())
    by_pair = defaultdict(list)
    for index, font in enumerate(native['fonts']):
        capture = json.loads((args.capture_dir / f'optikern-native46-aa-{index:02d}.json').read_text())
        if capture['family'] != font['family'] or capture['upm'] != font['upm']:
            raise ValueError('Native capture/report mismatch')
        for master, captured in zip(font['masters'], capture['masters']):
            shapes = {r['pair']: r for r in captured['pairs']}
            for entry in master['rows']:
                pair = entry['pair']
                row = saved.get((font['sample_label'], pair))
                if row is None or row['author'] == 0:
                    continue
                shift = round(prediction(row, 89) * 80 / 1000)
                measured = contact(shapes[pair], shift)
                if measured is None:
                    continue
                measured['signed_error'] = prediction(row, 89) - row['author']
                by_pair[pair].append(measured)
    result = {'source': 'hash-checked 46 font binaries and private native Glyphs 8x coverage captures',
              'author_overlap_parity': parity,
              'strength': 89,
              'contact_tolerance_px': 2,
              'method': 'Mean of both contour-boundary pixel counts within 2 px of minimum Euclidean clearance, divided by reference height',
              'limitations': ['Raster contact is a diagnostic; its 2 px tolerance was chosen before this comparison but is not a perceptual law.',
                              'Boundary counts are not visibility filtered and can include non-facing contour fragments.',
                              'Spearman association within a pair does not establish a causal or independent predictor.',
                              'Placement rounded to the closest 80 px raster shift after strength; this is not exact outline geometry.',
                              'No new kerning model or threshold was fitted.'],
              'pairs': {}}
    for pair, rows in sorted(by_pair.items()):
        extent = [r['near_contact_per_body_height'] for r in rows]
        distance = [r['clearance_px'] for r in rows]
        error = [r['signed_error'] for r in rows]
        def rho(values):
            value = float(spearmanr(values, error).statistic) if len(values) >= 5 else None
            return value if value is not None and np.isfinite(value) else None
        result['pairs'][pair] = {'observations': len(rows),
                                 'median_contact_extent': statistics.median(extent),
                                 'median_clearance_px': statistics.median(distance),
                                 'mean_signed_error': statistics.mean(error),
                                 'mae': statistics.mean(abs(v) for v in error),
                                 'spearman_extent_error': rho(extent),
                                 'spearman_minimum_error': rho(distance)}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    for pair in ('AV', 'VA', 'AT', 'TA'):
        print(pair, result['pairs'][pair])


if __name__ == '__main__':
    main()
