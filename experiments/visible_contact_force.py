"""Research-only first-visible-contact horizontal force; no Glyphs integration."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from experiments.force_equilibrium import contour, overlap, run as old_run

ANGLES = np.deg2rad(np.array([-60., -30., 0., 30., 60.]))


def cast(points, normals, own, target, source_offset, target_offset, radius, rho, lam, d0, directed, stride, side, projection):
    n = len(points)
    if n == 0:
        return 0., 0., []
    c, s = np.cos(ANGLES), np.sin(ANGLES)
    dx = normals[:, 0, None]*c - normals[:, 1, None]*s
    dy = normals[:, 0, None]*s + normals[:, 1, None]*c
    if directed:
        weights = np.exp(-0.5*(ANGLES/np.deg2rad(30))**2)
    else:
        weights = np.ones(len(ANGLES))
    weights /= weights.sum()  # Normalize over *all* emitted rays, including blocked rays.
    steps = np.arange(1.5, radius+0.5, 1.)
    px = points[:, 0, None, None] + source_offset + dx[:, :, None]*steps
    py = points[:, 1, None, None] + dy[:, :, None]*steps
    yy = np.rint(py).astype(int)
    xx = np.rint(px).astype(int)
    def lookup(mask, offset):
        mx = xx-offset
        inside = (yy >= 0) & (yy < mask.shape[0]) & (mx >= 0) & (mx < mask.shape[1])
        out = np.zeros(inside.shape, bool)
        out[inside] = mask[yy[inside], mx[inside]]
        return out
    hit_own = lookup(own, source_offset)
    hit_target = lookup(target, target_offset)
    first_event = hit_own | hit_target
    first_index = first_event.argmax(axis=2)
    any_event = first_event.any(axis=2)
    first_target = np.take_along_axis(hit_target, first_index[:, :, None], axis=2)[:, :, 0]
    valid = any_event & first_target
    distance = steps[first_index]
    ratio = rho/lam*np.exp(d0*(1/rho-1/lam))
    local = (ratio/rho*np.exp(-distance/rho) - np.exp(-distance/lam)/lam)
    signed_x = side*dx  # left emitter: +r_x; right emitter: -r_x
    horizontal = np.abs(dx) if projection == 'absolute' else signed_x
    contribution = np.where(valid, local*horizontal*weights[None, :]*stride, 0.)
    active = valid.any(axis=1).sum()*stride
    records = [{'point': points[i].tolist(), 'ray_angle_degrees': float(np.rad2deg(ANGLES[j])),
                'distance': float(distance[i,j]), 'horizontal_force': float(contribution[i,j]),
                'signed_projection': float(signed_x[i,j]), 'reverse': bool(signed_x[i,j] < 0)}
               for i,j in zip(*np.where(valid))]
    return float(contribution.sum()), float(active), records


def force_curve(left, right, shifts, rho, lam, d0, directed, stride=2, projection='absolute'):
    if projection not in ('absolute', 'signed'):
        raise ValueError('Unknown projection')
    lp, ln = contour(left, stride)
    rp, rn = contour(right, stride)
    radius = round(4*lam)
    curve = []
    for k in shifts:
        if overlap(left, right, k):
            curve.append({'shift_px': int(k), 'force': None, 'collision': True})
            continue
        lf, la, lr = cast(lp, ln, left, right, 0, k, radius, rho, lam, d0, directed, stride, 1, projection)
        rf, ra, rr = cast(rp, rn, right, left, k, 0, radius, rho, lam, d0, directed, stride, -1, projection)
        # Two directions estimate one contact system, so average them.
        force = (lf+rf)/2
        curve.append({'shift_px': int(k), 'force': force, 'collision': False,
                      'active_contour_px': (la+ra)/2, 'visible_rays': len(lr)+len(rr),
                      'reverse_rays': sum(x['reverse'] for x in lr+rr),
                      'reverse_force': sum(x['horizontal_force'] for x in lr+rr if x['reverse'])/2,
                      'reverse_abs_force': sum(abs(x['horizontal_force']) for x in lr+rr if x['reverse'])/2,
                      'total_abs_force': sum(abs(x['horizontal_force']) for x in lr+rr)/2,
                      'top_contacts': sorted(lr+rr, key=lambda x: abs(x['horizontal_force']), reverse=True)[:5]})
    # At 80 px/em, less than 0.1 em of active contour is too little evidence
    # for a whole-pair equilibrium. This is a fixed resolution rule, not a fit.
    min_active = 8.0
    roots = []
    for a,b in zip(curve,curve[1:]):
        if (a['force'] is not None and b['force'] is not None
                and a['active_contour_px'] >= min_active
                and b['active_contour_px'] >= min_active
                and a['force'] > 0 >= b['force']):
            roots.append(a if abs(a['force']) <= abs(b['force']) else b)
    # Do not silently call a boundary optimum or an absent force a solution.
    best = min(roots, key=lambda r: (abs(r['force']), abs(r['shift_px']))) if roots else None
    for row in curve:
        if row is not best:
            row.pop('top_contacts', None)
    return {'best_shift_px': None if best is None else best['shift_px'],
            'status': 'stable_root' if best else 'undefined',
            'minimum_active_contour_px': min_active, 'curve': curve}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--font-dir', type=Path, required=True)
    p.add_argument('--fonts', nargs='+', required=True)
    p.add_argument('--compare-projection', action='store_true',
                   help='Compare absolute and signed projection with fixed directed rays')
    p.add_argument('--output', type=Path, default=Path('docs/research/visible-contact-force-pilot.json'))
    args = p.parse_args()
    from PIL import ImageFont
    from experiments.font_benchmark import render_pair
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    manifest = {r['file']:r['sha256'] for r in json.loads(Path('docs/benchmarks/corpus46-manifest.json').read_text())}
    output = []
    for name in args.fonts:
        path = args.font_dir/name
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest[name]:
            raise ValueError('Font hash mismatch: '+name)
        # Reuse the fixed pilot scales; no fitting on these three fonts.
        prior = old_run(path)
        font = ImageFont.truetype(str(path), 80, layout_engine=ImageFont.Layout.BASIC)
        with TTFont(path) as tt:
            upm = tt['head'].unitsPerEm
        hf = hb.Font(hb.Face(data)); hf.scale=(upm,upm)
        def advance(char):
            buf=hb.Buffer();buf.add_str(char);buf.guess_segment_properties()
            hb.shape(hf,buf,{'kern':False,'liga':False,'clig':False})
            return sum(x.x_advance for x in buf.glyph_positions)/upm*80
        rows=[]
        for item in prior['pairs']:
            pair=item['pair']
            masks,_=render_pair(font,pair,80,advance=advance(pair[0]),raqm=False)
            shifts=list(range(-19,13))
            row={'pair':pair,'author_per_1000':item['author_per_1000']}
            variants = (('absolute', True, 'absolute'), ('signed', True, 'signed')) if args.compare_projection else (('directed', True, 'absolute'), ('uniform', False, 'absolute'))
            for kind,directed,projection in variants:
                row[kind]=force_curve(*masks,shifts,rho=2,lam=8,d0=prior['d0_px'],directed=directed,projection=projection)
                best=row[kind]['best_shift_px']
                row[kind]['best_per_1000']=None if best is None else round(best*1000/80)
            rows.append(row)
        output.append({'font':name,'sha256':prior['sha256'],'d0_px':prior['d0_px'],'pairs':rows})
        keys = ('absolute', 'signed') if args.compare_projection else ('directed', 'uniform')
        print(name,[(r['pair'],*(r[key]['best_per_1000'] for key in keys)) for r in rows],flush=True)
    args.output.write_text(json.dumps({'status':'exploratory; no parameter tuning',
                                       'comparison':'projection sign' if args.compare_projection else 'ray weights',
                                       'fonts':output},indent=2)+'\n')


if __name__=='__main__':
    main()
