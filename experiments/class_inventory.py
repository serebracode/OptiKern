"""Plan physical side groups for every visible glyph, including unencoded ones.
Run: python -m experiments.class_inventory font.ttf --output groups.json
No kerning mutation; representative counts are estimates, not solver speedups.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import time
import numpy as np
from fontTools.ttLib import TTFont
import freetype
from scipy.ndimage import label
from optikern.side_classes import Silhouette, build_side_groups


def inventory(path, size=128, depth=12, tolerance=1, base_candidates=False):
    started = time.monotonic()
    with TTFont(path) as tt:
        names = tt.getGlyphOrder()
        family = tt['name'].getDebugName(4)
        mono = bool(tt['post'].isFixedPitch)
        units = tt['head'].unitsPerEm
        widths = tt['hmtx'].metrics
    face = freetype.Face(path)
    face.set_pixel_sizes(0, size)
    bitmaps = {}; skipped = {}
    for gid, name in enumerate(names):
        if gid == 0:
            skipped[name] = 'notdef'; continue
        face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_AUTOHINT)
        slot = face.glyph; b = slot.bitmap
        if not b.width or not b.rows or widths[name][0] <= 0:
            skipped[name] = 'empty_or_nonpositive_advance'; continue
        a = np.asarray(b.buffer, dtype=np.uint8).reshape(b.rows, abs(b.pitch))[:, :b.width] >= 128
        if not a.any():
            skipped[name] = 'empty_at_resolution'; continue
        bitmaps[name] = (a, slot.bitmap_left, slot.bitmap_top, round(widths[name][0]*size/units))
    if not bitmaps:
        raise ValueError('No eligible visible positive-advance glyphs in font')
    top = max(v[2] for v in bitmaps.values())
    bottom = min(v[2]-len(v[0]) for v in bitmaps.values())
    glyphs = {}
    decorated = []
    for name, (a,x,y,advance) in bitmaps.items():
        mask = np.zeros((top-bottom, a.shape[1]), bool)
        mask[top-y:top-y+len(a)] = a
        if base_candidates:
            labels, count = label(mask)
            areas = np.bincount(labels.ravel()); areas[0] = 0
            main = int(areas.argmax())
            if count > 1 and areas[main] / mask.sum() >= .8:
                mask = labels == main
                decorated.append(name)
        glyphs[name] = Silhouette(mask, x, advance)
    plan = build_side_groups({'default': glyphs}, depth=depth, tolerance=tolerance)
    plan.update(detached_detail_candidates=decorated, requires_full_outline_exception_checks=True, font=family, sha256=hashlib.sha256(open(path,'rb').read()).hexdigest(),
                size=size, skipped=skipped, fixed_pitch=mono,
                policy='preserve_advances' if mono else 'candidate_analysis_only',
                seconds=round(time.monotonic()-started, 3))
    return plan


def task(args):
    return inventory(*args)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fonts', nargs='+'); p.add_argument('--size', type=int, default=128)
    p.add_argument('--tolerance', type=float, default=1)
    p.add_argument('--base-candidates', action='store_true', help='Propose inheritance from dominant component; requires exception checks')
    p.add_argument('--depth', type=int, default=12); p.add_argument('--workers', type=int, default=1)
    p.add_argument('--output', default='groups.json'); a=p.parse_args()
    if a.workers < 1 or a.size < 16 or a.depth < 1: p.error('Invalid workers/size/depth')
    jobs=[(path,a.size,a.depth,a.tolerance,a.base_candidates) for path in a.fonts]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        reports=list(pool.map(task,jobs))
    with open(a.output,'w') as f: json.dump(reports,f,ensure_ascii=False,indent=2)
    for report in reports: print(report['font'],report['summary'],report['seconds'])
