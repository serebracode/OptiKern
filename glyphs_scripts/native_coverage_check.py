"""Collect detached native outlines for a private coverage experiment.

Never saves or modifies a font. Previously open documents remain open; only
fonts quietly opened by this function are closed by it.
"""
import json,math,time
from pathlib import Path
from GlyphsApp import Glyphs
from AppKit import NSPoint,NSAffineTransform
from coverage_raster import raster_coverage

PAIRS=('HH','nn','AV','VA','AT','TA','HO','OH','no','oo')


def collect(source,output,pairs=PAIRS,sampling=(4,8),antialias=False):
    start=time.monotonic();existing=list(Glyphs.fonts)
    font=next((f for f in existing if str(f.filepath)==source),None)
    opened=font is None
    if opened:font=Glyphs.open(source,showInterface=False)
    if font is None:raise RuntimeError('Cannot read native font')
    before=str(font.kerning);result={'family':str(font.familyName),'upm':float(font.upm),'antialias':antialias,'masters':[]}
    try:
        scale=80/float(font.upm)
        for master in font.masters:
            rows=[]
            for pair in pairs:
                layers=[font.glyphs[n].layers[master.id] for n in pair]
                paths=[]
                for layer,offset in zip(layers,(0,float(layers[0].width))):
                    path=layer.completeBezierPath
                    if callable(path):path=path()
                    path=path.copy();transform=NSAffineTransform.transform();transform.translateXBy_yBy_(offset,0);path.transformUsingAffineTransform_(transform);paths.append(path)
                bounds=[p.bounds() for p in paths]
                x0=math.floor(min(b.origin.x for b in bounds)*scale)-2
                x1=math.ceil(max(b.origin.x+b.size.width for b in bounds)*scale)+2
                bottom=math.floor(min(0,*(b.origin.y for b in bounds))*scale)-2
                top=math.ceil(max(.7*font.upm,*(b.origin.y+b.size.height for b in bounds))*scale)+2
                rasters={str(s):[raster_coverage(p,scale,x0,bottom,x1-x0,top-bottom,s,antialias=antialias) for p in paths] for s in sampling}
                binary=[[[int(p.containsPoint_(NSPoint((x+.5)/scale,(top-y-.5)/scale))) for x in range(x0,x1)] for y in range(top-bottom)] for p in paths]
                rows.append({'pair':pair,'band':[top-56,top],'binary':binary,'coverage':rasters})
            result['masters'].append({'name':str(master.name),'pairs':rows})
        if str(font.kerning)!=before:raise RuntimeError('Native kerning changed unexpectedly')
        result.update(seconds=time.monotonic()-start,source_kerning_unchanged=True)
        Path(output).write_text(json.dumps(result,ensure_ascii=False))
        print(result['family'],len(result['masters']),'masters',round(result['seconds'],3),'seconds; kerning unchanged')
    finally:
        if opened:font.close(ignoreChanges=True)
