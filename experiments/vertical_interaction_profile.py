"""Inspect rowwise optical interaction without changing the product model.

Input is a private native Glyphs capture; keep its masks and the SVG plot out
of the repository. The printed summary contains only derived aggregate values.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from optikern.directional_field import Config
from optikern.coverage_field import CoveragePairModel


def profile(item, shift):
    masks = item['coverage']['8']
    model = CoveragePairModel(*masks, item['band'], (shift,), Config(sigmas=(5., 10.)))
    partial = model._interaction(shift)
    if partial is None:
        return {'pair': item['pair'], 'shift': shift, 'safe': False}
    energy, raw, _, clearance, white, parts = partial
    ay0, ay1, ax0, ax1 = model._a_box
    by0, by1, bx0, bx1 = model._b_box
    y0, y1 = max(ay0, by0), min(ay1, by1)
    x0, x1 = max(ax0, bx0 + shift, 0), min(ax1, bx1 + shift, model.left.shape[1])
    density = np.zeros_like(white, dtype=float)
    for a, _, _, wb, _ in parts:
        density += np.einsum('iyx,iyx->yx', a, wb, optimize=False) * white
    assert density.shape == (y1-y0, x1-x0)
    rows = density.sum(axis=1)
    # Facing contour envelopes define a horizontal white corridor only when
    # both silhouettes occupy the row. Other white pockets remain in the full
    # field and are deliberately not discarded here.
    left = model.left[y0:y1]
    right = model.right[y0:y1]
    lp, rp = left.any(axis=1), right.any(axis=1)
    le = left.shape[1]-1-left[:, ::-1].argmax(axis=1)
    re = right.argmax(axis=1)+shift
    gap = np.where(lp & rp, re-le-1, np.nan).astype(float)
    xx = np.arange(x0, x1)[None, :]
    corridor = (lp & rp)[:, None] & (xx > le[:, None]) & (xx < re[:, None])
    corridor_mass = float(density[corridor].sum())
    band_top = model.splits[0] - model.height/3
    band_bottom = band_top + model.height
    body = (np.arange(y0, y1) >= band_top) & (np.arange(y0, y1) < band_bottom)
    active = body & np.isfinite(gap)
    return {
        'pair': item['pair'], 'shift': shift, 'safe': True,
        'energy': float(energy), 'raw': float(raw), 'clearance_px': float(clearance),
        'body_rows_with_two_contours': int(active.sum()),
        'body_rows': int(body.sum()),
        'body_gap_min_px': float(np.nanmin(gap[active])) if active.any() else None,
        'body_gap_median_px': float(np.nanmedian(gap[active])) if active.any() else None,
        'body_gap_max_px': float(np.nanmax(gap[active])) if active.any() else None,
        'interaction_in_facing_corridor_fraction': corridor_mass / float(density.sum()) if density.sum() else None,
        'body_interaction_fraction': float(rows[body].sum()/rows.sum()) if rows.sum() else None,
        'row_y': np.arange(y0, y1).tolist(), 'row_gap': [None if np.isnan(v) else float(v) for v in gap],
        'row_interaction': rows.tolist(), 'band': [float(band_top), float(band_bottom)],
    }


def svg(profiles, path):
    width, height = 900, 470
    colors = ['#1560bd', '#d07116', '#6a3cad', '#18805c']
    visible = [p for p in profiles if p['safe']]
    ymin, ymax = visible[0]['band']
    def x(y): return 75 + (y-ymin)/(ymax-ymin or 1)*770
    gaps = [v for p in visible for y,v in zip(p['row_y'],p['row_gap']) if ymin<=y<ymax and v is not None]
    interactions = [v for p in visible for y,v in zip(p['row_y'],p['row_interaction']) if ymin<=y<ymax]
    gapmax = max(gaps,default=1.) or 1.
    imax = max(interactions,default=1.) or 1.
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="75" y="25" font-family="sans-serif" font-size="16">Visible gap and optical field interaction across the reference height</text>',
           '<text x="75" y="52" font-family="sans-serif" font-size="12">White corridor width (pixels)</text>',
           '<text x="75" y="257" font-family="sans-serif" font-size="12">Interaction density integrated across each row (common scale)</text>',
           '<path d="M75 215H845M75 65V215M75 420H845M75 270V420" stroke="#555" fill="none"/>',
           '<text x="75" y="450" font-family="sans-serif" font-size="11">top of reference band → bottom of reference band</text>']
    for n, p in enumerate(profiles):
        if not p['safe']: continue
        color=colors[n % len(colors)]
        gap_points = ' '.join(f'{x(y):.2f},{215-v/gapmax*135:.2f}' for y,v in zip(p['row_y'],p['row_gap']) if ymin<=y<ymax and v is not None)
        interaction_points = ' '.join(f'{x(y):.2f},{420-v/imax*135:.2f}' for y,v in zip(p['row_y'],p['row_interaction']) if ymin<=y<ymax)
        out.append(f'<polyline points="{gap_points}" fill="none" stroke="{color}" stroke-width="2"/>')
        out.append(f'<polyline points="{interaction_points}" fill="none" stroke="{color}" stroke-width="2"/>')
        out.append(f'<text x="{650+n*67}" y="52" font-family="sans-serif" font-size="12" fill="{color}">{p["pair"]}</text>')
    out.append('</svg>')
    path.write_text('\n'.join(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--pairs', default='HH,AV,AT')
    parser.add_argument('--shift', type=int, default=0)
    parser.add_argument('--svg', type=Path)
    args = parser.parse_args()
    data = json.loads(args.capture.read_text())
    items = {p['pair']:p for p in data['masters'][0]['pairs']}
    profiles = [profile(items[name], args.shift) for name in args.pairs.split(',')]
    if args.svg: svg(profiles, args.svg)
    for p in profiles:
        print(json.dumps({k:v for k,v in p.items() if not k.startswith('row_')}, ensure_ascii=False))


if __name__ == '__main__': main()
