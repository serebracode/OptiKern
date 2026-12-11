"""Research-only directed contour-potential kerning experiment.

Run: .venv/bin/python -m experiments.force_equilibrium --font-dir ../OptiKern-research-data/optikern-corpus46 --fonts PT-Sans.ttf Spectral-Regular.ttf Inter-Regular.ttf
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import ImageFont
from fontTools.ttLib import TTFont
from scipy.ndimage import binary_erosion, gaussian_filter
from scipy.spatial import cKDTree

from experiments.font_benchmark import render_pair


def contour(mask, stride=2):
    ink = np.asarray(mask, dtype=bool)
    border = ink & ~binary_erosion(ink)
    y, x = np.where(border)
    take = np.arange(len(x)) % stride == 0
    y, x = y[take], x[take]
    smooth = gaussian_filter(ink.astype(float), 1.0)
    gy, gx = np.gradient(smooth)
    normal = np.stack((-gx[y, x], -gy[y, x]), axis=1)
    norm = np.linalg.norm(normal, axis=1)
    valid = norm > 1e-5
    return np.stack((x[valid], y[valid]), axis=1).astype(float), normal[valid] / norm[valid, None]


def overlap(left, right, shift):
    width = left.shape[1]
    if shift >= 0:
        return shift < width and bool(np.any(left[:, shift:] & right[:, :width-shift]))
    amount = -shift
    return amount < width and bool(np.any(left[:, :width-amount] & right[:, amount:]))


def energies(left, right, shifts, rho, lam, d0, directed=True, stride=2):
    lp, ln = contour(left, stride)
    rp, rn = contour(right, stride)
    if not len(lp) or not len(rp):
        raise ValueError('Empty contour')
    ratio = rho / lam * np.exp(d0 * (1/rho - 1/lam))
    radius = 4 * lam
    tree = cKDTree(lp)
    rows = []
    for k in shifts:
        if overlap(left, right, k):
            rows.append({'shift_px': int(k), 'energy': None, 'collision': True})
            continue
        moved = rp + (k, 0)
        near = tree.query_ball_point(moved, radius)
        ri = np.repeat(np.arange(len(rp)), [len(v) for v in near])
        li = np.fromiter((i for group in near for i in group), dtype=int)
        if not len(li):
            rows.append({'shift_px': int(k), 'energy': 0., 'collision': False})
            continue
        vector = moved[ri] - lp[li]
        distance = np.linalg.norm(vector, axis=1)
        keep = distance > 1e-7
        li, ri, vector, distance = li[keep], ri[keep], vector[keep], distance[keep]
        direction = vector / distance[:, None]
        alignment = np.maximum(0., np.sum(ln[li] * direction, axis=1)) * np.maximum(0., -np.sum(rn[ri] * direction, axis=1)) if directed else np.ones(len(distance))
        repulsion = ratio * np.exp(-distance/rho)
        attraction = alignment * np.exp(-distance/lam)
        contribution = repulsion - attraction
        rows.append({'shift_px': int(k), 'energy': float(contribution.sum() * stride * stride), 'collision': False,
                     'repulsion': float(repulsion.sum() * stride * stride), 'attraction': float(attraction.sum() * stride * stride),
                     'top_contacts': [{'left': lp[li[i]].tolist(), 'right': moved[ri[i]].tolist(), 'contribution': float(contribution[i] * stride * stride)} for i in np.argsort(contribution)[:5]]})
    valid = [r for r in rows if r['energy'] is not None]
    if not valid:
        raise ValueError('No valid shift')
    best = min(valid, key=lambda r: (r['energy'], abs(r['shift_px'])))
    for row in rows:
        if row is not best:
            row.pop('top_contacts', None)
    return {'best_shift_px': best['shift_px'], 'boundary': best['shift_px'] in (shifts[0], shifts[-1]), 'curve': rows}


def run(font_path, size=80, pairs=('HH', 'AV', 'AT', 'To')):
    data = font_path.read_bytes()
    font = ImageFont.truetype(str(font_path), size, layout_engine=ImageFont.Layout.BASIC)
    with TTFont(font_path) as tt:
        upm = tt['head'].unitsPerEm
    hbfont = hb.Font(hb.Face(data))
    hbfont.scale = (upm, upm)
    def length(text, kern):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hbfont, buf, {'kern': kern, 'liga': False, 'clig': False})
        return sum(item.x_advance for item in buf.glyph_positions) / upm
    def render(text):
        return render_pair(font, text, size, advance=length(text[0], False)*size, raqm=False)
    hh, _ = render('HH')
    # HH supplies one font-specific density scale, not a target interaction energy.
    a, b = hh
    common = a.any(axis=1) & b.any(axis=1)
    right_a = a.shape[1] - 1 - a[:, ::-1].argmax(axis=1)
    left_b = b.argmax(axis=1)
    d0 = max(1., float(np.median((left_b-right_a-1)[common])))
    shifts = list(range(round(-.24*size), round(.15*size)+1))
    results = []
    for pair in pairs:
        masks, _ = render(pair)
        row = {'pair': pair, 'author_per_1000': (length(pair, True)-length(pair, False))*1000}
        for name, directed in (('directed', True), ('isotropic', False)):
            row[name] = energies(*masks, shifts, rho=size/40, lam=size/10, d0=d0, directed=directed)
            row[name]['best_per_1000'] = round(row[name]['best_shift_px']*1000/size)
        results.append(row)
    return {'font': font_path.name, 'sha256': hashlib.sha256(data).hexdigest(), 'size_px': size, 'd0_px': d0,
            'rho_px': size/40, 'lambda_px': size/10, 'pairs': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, required=True)
    parser.add_argument('--fonts', nargs='+', required=True)
    parser.add_argument('--output', type=Path, default=Path('docs/research/force-equilibrium-pilot.json'))
    args = parser.parse_args()
    manifest = json.loads(Path('docs/benchmarks/corpus46-manifest.json').read_text())
    hashes = {x['file']: x['sha256'] for x in manifest}
    output = []
    for name in args.fonts:
        path = args.font_dir / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f'Font hash mismatch: {name}')
        result = run(path)
        output.append(result)
        print(name, [(r['pair'], r['directed']['best_per_1000'], r['isotropic']['best_per_1000'], round(r['author_per_1000'])) for r in result['pairs']], flush=True)
    args.output.write_text(json.dumps({'status': 'exploratory pilot; not production validated', 'fonts': output}, indent=2)+'\n')


if __name__ == '__main__':
    main()
