# MenuTitle: OptiKern Research Preview (read-only)
# -*- coding: utf-8 -*-
"""Selected master. No kerning, metrics, groups or outlines are changed."""
import os,sys,json,math,tempfile,subprocess
from pathlib import Path
from datetime import datetime
from GlyphsApp import Glyphs
from AppKit import NSPoint, NSAlert, NSSlider, NSView, NSTextField, NSMakeRect, NSAlertFirstButtonReturn

# If installed outside the clone, point this to the cloned repository.
ROOT=Path(os.environ.get('OPTIKERN_ROOT',str(Path(__file__).resolve().parents[1])))
PYTHON=ROOT/'.venv'/'bin'/'python'
SIZE=80
DEFAULT_STRENGTH=35
CAP_REFERENCE=('H','H')
LOWER_REFERENCE=('n','n')
DEFAULT='AV VA To ГА ДЛ ЩА УД ЖА ФО ЙЁ ıı @&'.split()
# Explicit glyph-name pairs permit testing unencoded and arbitrary forms.
CUSTOM_PAIRS=[]


def choose_strength():
    alert=NSAlert.alloc().init()
    alert.setMessageText_('OptiKern — Optical strength')
    alert.setInformativeText_('0% = unkerned advances; 100% = full model. Read-only preview.')
    view=NSView.alloc().initWithFrame_(NSMakeRect(0,0,320,58))
    slider=NSSlider.alloc().initWithFrame_(NSMakeRect(5,25,310,30))
    slider.setMinValue_(0); slider.setMaxValue_(100)
    slider.setNumberOfTickMarks_(21); slider.setAllowsTickMarkValuesOnly_(True)
    slider.setDoubleValue_(DEFAULT_STRENGTH)
    view.addSubview_(slider)
    for x,label in [(5,'0%'),(138,'50%'),(275,'100%')]:
        text=NSTextField.labelWithString_(label)
        text.setFrame_(NSMakeRect(x,0,45,20)); view.addSubview_(text)
    alert.setAccessoryView_(view)
    alert.addButtonWithTitle_('Calculate')
    alert.addButtonWithTitle_('Cancel')
    if alert.runModal()!=NSAlertFirstButtonReturn:return None
    return slider.doubleValue()


def main():
    font=Glyphs.font
    if font is None:raise RuntimeError('Open a font first')
    if not PYTHON.is_file():raise RuntimeError('Create the research venv: '+str(PYTHON))
    master=font.selectedFontMaster
    if master is None:raise RuntimeError('Select a master')
    strength=choose_strength()
    if strength is None:return
    upm=float(font.upm); scale=SIZE/upm
    cmap={}
    for g in font.glyphs:
        if g.unicode:
            try:cmap[chr(int(g.unicode,16))]=g
            except ValueError:pass

    def lookup(key):
        if len(key)==1 and key in cmap:return cmap[key]
        return font.glyphs[key]

    def item(ga,gb,reference):
        layers=[g.layers[master.id] for g in (ga,gb)]
        paths=[]
        for layer in layers:
            p=layer.completeBezierPath
            if callable(p):p=p()
            if p is None or p.isEmpty():raise ValueError('Empty outline')
            paths.append(p)
        offsets=[0.,float(layers[0].width)]
        bounds=[p.bounds() for p in paths]
        x0=math.floor(min(b.origin.x+o for b,o in zip(bounds,offsets))*scale)-2
        x1=math.ceil(max(b.origin.x+b.size.width+o for b,o in zip(bounds,offsets))*scale)+2
        y0=math.floor(min(0.,*(b.origin.y for b in bounds))*scale)-2
        y1=math.ceil(max(.7*upm,*(b.origin.y+b.size.height for b in bounds))*scale)+2
        if (x1-x0)*(y1-y0)>250000:raise ValueError('Raster too large for research pilot')
        masks=[]
        for p,o in zip(paths,offsets):
            mask=[]
            for row in range(y1-y0):
                y=(y1-row-.5)/scale
                mask.append([int(p.containsPoint_(NSPoint((x+.5)/scale-o,y))) for x in range(x0,x1)])
            if not any(map(any,mask)):raise ValueError('Empty raster')
            masks.append(mask)
        return {'names':[ga.name,gb.name],'reference':reference,'band':[y1-round(.7*SIZE),y1],'masks':masks}

    def ref(keys,fallback=None):
        gs=[lookup(k) for k in keys]
        if not all(gs) and fallback:gs=[lookup(k) for k in fallback]
        if not all(gs):return None
        return item(*gs,'cap')

    cap=ref(CAP_REFERENCE,('Н','Н'))
    if cap is None:raise RuntimeError('Choose CAP_REFERENCE glyph names present in this font')
    lower=ref(LOWER_REFERENCE,('н','н'))
    if lower is None:
        lower=cap
        print('No lower reference; using cap reference explicitly')
    references={'cap':cap,'lower':lower}
    selected=list(font.selectedLayers or [])
    if CUSTOM_PAIRS:
        candidates=CUSTOM_PAIRS
    elif len(selected)==2:
        candidates=[(selected[0].parent.name,selected[1].parent.name)]
    else:
        candidates=[tuple(p) for p in DEFAULT]
    pairs=[]
    for ka,kb in candidates:
        ga,gb=lookup(ka),lookup(kb)
        if ga is None or gb is None:
            print('Skipped missing:',ka,kb);continue
        def lower_case(g):
            try:return chr(int(g.unicode,16)).islower()
            except (ValueError,TypeError):return False
        reference='lower' if lower_case(ga) and lower_case(gb) else 'cap'
        try:pairs.append(item(ga,gb,reference))
        except Exception as e:print('Skipped',ga.name,gb.name,e)
    if not pairs:raise RuntimeError('No usable pair outlines')
    data={'size':SIZE,'strength':strength,'upm':upm,'master':master.name,'references':references,'pairs':pairs}
    folder=Path.home()/'Library'/'Application Support'/'OptiKern'/'reports'
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/('preview-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
    with tempfile.TemporaryDirectory() as tmp:
        inp=Path(tmp)/'input.json';inp.write_text(json.dumps(data))
        env=os.environ.copy();env['OPENBLAS_NUM_THREADS']='1';env['OMP_NUM_THREADS']='1'
        result=subprocess.run([str(PYTHON),'-m','experiments.glyphs_worker',str(inp),str(out)],cwd=str(ROOT),env=env,capture_output=True,text=True,timeout=300)
        if result.returncode:raise RuntimeError(result.stderr or result.stdout)
    report=json.loads(out.read_text())
    for row in report['pairs']:
        print('/'+'/'.join(row['names']),row.get('value',row.get('error')),'raw',row.get('raw_value'),'strength',row.get('strength'),'raster check',row.get('scaled_raster_check'),'ratio',row.get('energy_ratio'),'boundary',row.get('boundary'))
    font.newTab('\n'.join('/'+'/'.join(p['names']) for p in report['pairs']))
    print('OptiKern: read-only report:',out)
    print('Edit tab displays EXISTING kerning, not computed results. Scaled values in report are absolute proposed kerning relative to unkerned advances; do not apply if scaled_raster_check is false.')

Glyphs.showMacroWindow()
try:main()
except Exception:
    import traceback
    traceback.print_exc()
