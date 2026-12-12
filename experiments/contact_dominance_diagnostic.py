"""Read-only contribution audit for the frozen visible-contact force model."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import uharfbuzz as hb
from PIL import ImageFont

from experiments.font_benchmark import render_pair
from experiments.orientation_ablation import cast_both, contour, overlap


def contributions(masks, k, d0):
    left, right = masks
    lp, ln = contour(left, 2)
    rp, rn = contour(right, 2)
    _, la, ld = cast_both(lp, ln, left, right, 0, k, 32, 2, 8, d0, 2, 1, True)
    _, ra, rd = cast_both(rp, rn, right, left, k, 0, 32, 2, 8, d0, 2, -1, True)
    points = []
    for side, records, offset in (('L', ld, 0), ('R', rd, k)):
        for item in records:
            points.append({'id':(side, round(item['x']-offset), round(item['y'])),
                           'y':item['y'], 'force':item['directed_force']/2})
    return points, (la+ra)/2


def root_without(masks, d0, excluded):
    curve = []
    for k in range(-19, 13):
        if overlap(*masks,k):
            curve.append({'k':k,'force':None,'active':0,'remaining':0})
            continue
        points, active = contributions(masks, k, d0)
        remain = [p for p in points if p['id'] not in excluded]
        curve.append({'k':k, 'force':sum(p['force'] for p in remain),
                      'active':active, 'remaining':len(remain)})
    roots = []
    for a,b in zip(curve,curve[1:]):
        if (a['force'] is not None and b['force'] is not None
                and a['active'] >= 8 and b['active'] >= 8
                and a['remaining'] >= 8 and b['remaining'] >= 8
                and a['force'] > 0 >= b['force']):
            roots.append(a['k']+a['force']/(a['force']-b['force']))
    return min(roots,key=abs) if roots else None


def audit_pair(masks, d0, original_root, author):
    points, active = contributions(masks, original_root, d0)
    ranked = sorted(points,key=lambda p:abs(p['force']),reverse=True)
    count=math.ceil(len(ranked)*.1)
    top=ranked[:count]
    total_abs=sum(abs(p['force']) for p in points)
    lo=min(p['y'] for p in points)
    hi=max(p['y'] for p in points)
    bands=[]
    for band in range(3):
        selected=[p for p in points if min(2,int(3*(p['y']-lo)/(hi-lo+1)))==band]
        bands.append({'band':('top','middle','bottom')[band], 'points':len(selected),
                      'signed_force':sum(p['force'] for p in selected),
                      'absolute_force':sum(abs(p['force']) for p in selected)})
    removed=root_without(masks,d0,{p['id'] for p in top})
    return {'author_per_1000':author,'root_px':original_root,'active_contour_px':active,
            'points':len(points),'net_force':sum(p['force'] for p in points),
            'positive_force':sum(p['force'] for p in points if p['force']>0),
            'negative_force':sum(p['force'] for p in points if p['force']<0),
            'top_decile_points':count,'top_decile_absolute_share':sum(abs(p['force']) for p in top)/total_abs,
            'root_without_top_decile_px':removed,'root_change_px':None if removed is None else removed-original_root,
            'vertical_bands':bands}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--predictions',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    hashes={r['file']:r['sha256'] for r in json.loads(args.manifest.read_text())}
    saved=json.loads(args.predictions.read_text())
    result=[]
    for font_record in saved['fonts']:
        name=font_record['font']
        path=args.font_dir/name
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=hashes[name]:raise ValueError('Font hash mismatch: '+name)
        face=hb.Face(data);hf=hb.Font(face);hf.scale=(face.upem,face.upem)
        font=ImageFont.truetype(str(path),80,layout_engine=ImageFont.Layout.BASIC)
        def advance(char):
            buffer=hb.Buffer();buffer.add_str(char);buffer.guess_segment_properties()
            hb.shape(hf,buffer,{'kern':False,'liga':False,'clig':False})
            return sum(p.x_advance for p in buffer.glyph_positions)/face.upem*80
        rows=[]
        for item in font_record['pairs']:
            if item['pair']=='HH':continue
            pair=item['pair']
            masks,_=render_pair(font,pair,80,advance=advance(pair[0]),raqm=False)
            root=item['quarter_pixel']['same_density']['directed_root_px']
            rows.append({'pair':pair,**audit_pair(masks,font_record['d0_px'],root,item['author_per_1000'])})
        result.append({'font':name,'sha256':hashes[name],'pairs':rows})
        print(name,[(r['pair'],round(r['top_decile_absolute_share'],3),None if r['root_change_px'] is None else round(r['root_change_px'],2)) for r in rows],flush=True)
    args.output.write_text(json.dumps({'status':'diagnostic; no model refit','fonts':result},indent=2)+'\n')


if __name__=='__main__':main()
