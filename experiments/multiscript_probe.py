"""Smoke test on arbitrary encoded glyph pairs, not a shaped-text benchmark.
Run from repository root: python -m experiments.multiscript_probe FONT
Requires Pillow and fontTools in addition to the research dependencies.
"""
import argparse
import json
from dataclasses import asdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from optikern.directional_field import Config, PairModel
from optikern.local_geometry import describe

DEFAULT_PAIRS = ('HH','AV','To','НН','ГА','ЖА','ФО','ДЛ','ЩУ','ЙЁ','їў','ЯТ','ΛΩ','ΑΤ','18','%+','()','@&','→←')


def probe(path, pairs=DEFAULT_PAIRS, size=64):
    with TTFont(path) as tt:
        cmap = tt.getBestCmap()
    font = ImageFont.truetype(path,size,layout_engine=ImageFont.Layout.BASIC)
    results = []
    for pair in pairs:
        if len(pair) != 2 or any(ord(c) not in cmap for c in pair):
            results.append({'pair':pair,'status':'unsupported or not two codepoints'})
            continue
        left, right = pair
        advance = round(font.getlength(left))
        x, y = size, size*2
        masks = []
        for char, offset in ((left,0),(right,advance)):
            im = Image.new('L',(size*5,size*4))
            ImageDraw.Draw(im).text((x+offset,y),char,font=font,fill=255,anchor='ls')
            masks.append(np.asarray(im)>=128)
        if not all(m.any() for m in masks):
            results.append({'pair':pair,'status':'empty silhouette'})
            continue
        geom = [describe(m,size/16) for m in masks]
        cfg = Config(sigmas=(size/16,size/8))
        shifts = (-3,0,3)
        model = PairModel(*masks,(y-round(size*.72),y),shifts,cfg)
        row = {'pair':pair,'topology':[[g.components,g.counters] for g in geom]}
        row['metrics'] = [asdict(m) if (m:=model.measure(d)) is not None else None for d in shifts]
        results.append(row)
    return results


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('font')
    p.add_argument('pairs',nargs='*')
    p.add_argument('--size',type=int,default=64)
    args=p.parse_args()
    print(json.dumps(probe(args.font,args.pairs or DEFAULT_PAIRS,args.size),ensure_ascii=False,indent=2))
