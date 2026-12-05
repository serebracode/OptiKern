# MenuTitle: OptiKern Research Preview (read-only)
# -*- coding: utf-8 -*-
"""Master or static instance preview. Only OptiKern profile metadata may change."""
import os,sys,json,math,tempfile,subprocess
from pathlib import Path
from datetime import datetime
from GlyphsApp import Glyphs, INSTANCETYPESINGLE
from AppKit import (NSPoint, NSAlert, NSView, NSTextField, NSMakeRect,
                    NSAlertFirstButtonReturn, NSAlertSecondButtonReturn,
                    NSComboBox, NSPopUpButton, NSScrollView)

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


PROFILE_KEY='com.serebracode.optikern.strength.v1'

def saved_strength(owner):
    try:
        value=owner.userData[PROFILE_KEY]
        if value is not None:
            value=float(value)
            if math.isfinite(value) and 0<=value<=100:return value
    except (KeyError, TypeError, ValueError):
        pass
    return DEFAULT_STRENGTH


def choose_strength(source,master):
    # A variable export setting is not a single coordinate in design space.
    instances=[i for i in source.instances if i.type==INSTANCETYPESINGLE]
    targets=[master]+instances
    labels=['Current master: '+master.name]+[
        i.name+'  ['+', '.join('%g'%float(v) for v in i.axes)+']'
        for i in instances]
    alert=NSAlert.alloc().init()
    alert.setMessageText_('OptiKern — Instance Strength')
    alert.setInformativeText_('Set 0–100% independently. Values are saved in the source font metadata. Preview uses unkerned advances and does not change kerning.')
    width=430; visible=min(300,30*len(targets)+8)
    view=NSView.alloc().initWithFrame_(NSMakeRect(0,0,width,visible+62))
    popup=NSPopUpButton.alloc().initWithFrame_pullsDown_(NSMakeRect(0,visible+28,width,26),False)
    popup.addItemsWithTitles_(labels)
    view.addSubview_(popup)
    note=NSTextField.labelWithString_('Preview target above; edit independent strength values below.')
    note.setFrame_(NSMakeRect(0,visible+4,width,22)); view.addSubview_(note)
    scroll=NSScrollView.alloc().initWithFrame_(NSMakeRect(0,0,width,visible))
    scroll.setHasVerticalScroller_(True)
    h=max(visible,30*len(targets)+8)
    content=NSView.alloc().initWithFrame_(NSMakeRect(0,0,width-18,h))
    controls=[]
    for n,(target,label) in enumerate(zip(targets,labels)):
        y=h-30*(n+1)
        title=NSTextField.labelWithString_(label)
        title.setFrame_(NSMakeRect(3,y,300,23));content.addSubview_(title)
        field=NSComboBox.alloc().initWithFrame_(NSMakeRect(306,y,82,25))
        field.setEditable_(True)
        field.addItemsWithObjectValues_([str(v) for v in range(0,101,5)])
        field.setStringValue_('%g'%saved_strength(target))
        content.addSubview_(field);controls.append(field)
        unit=NSTextField.labelWithString_('%')
        unit.setFrame_(NSMakeRect(390,y,18,23));content.addSubview_(unit)
    scroll.setDocumentView_(content)
    scroll.contentView().scrollToPoint_(NSPoint(0,max(0,h-visible)))
    scroll.reflectScrolledClipView_(scroll.contentView())
    view.addSubview_(scroll)
    alert.setAccessoryView_(view)
    alert.addButtonWithTitle_('Save & Calculate')
    alert.addButtonWithTitle_('Save Settings')
    alert.addButtonWithTitle_('Cancel')
    action=alert.runModal()
    if action not in (NSAlertFirstButtonReturn,NSAlertSecondButtonReturn):return None
    if not alert.window().makeFirstResponder_(None):
        raise ValueError('Finish editing the strength value')
    # Validate all values before mutating any metadata.
    values=[]
    for field in controls:
        value=float(str(field.stringValue()).strip())
        if not math.isfinite(value) or not 0<=value<=100:
            raise ValueError('All strengths must be in [0,100]')
        values.append(value)
    selected=int(popup.indexOfSelectedItem())
    if not 0<=selected<len(targets):raise ValueError('Select a preview target')
    for target,value in zip(targets,values):
        target.userData[PROFILE_KEY]=value
    if action==NSAlertSecondButtonReturn:
        print('OptiKern: instance strengths saved in font metadata; save the Glyphs document to persist.')
        return None
    return targets[selected],values[selected],selected!=0

def main():
    source=Glyphs.font
    if source is None:raise RuntimeError('Open a font first')
    master=source.selectedFontMaster
    if master is None:raise RuntimeError('Select a master')
    selection=choose_strength(source,master)
    if selection is None:return
    target,strength,is_instance=selection
    if not PYTHON.is_file():raise RuntimeError('Create the research venv: '+str(PYTHON))
    if is_instance:
        # Interpolate once. Never modify the source masters or their kerning.
        font=target.interpolatedFont
        if font is None or len(font.masters)!=1:
            raise RuntimeError('Instance interpolation did not yield one master')
        master=font.masters[0]
    else:
        font=source
    target_info={'kind':'instance' if is_instance else 'master','name':str(target.name),
                 'axes':[float(v) for v in target.axes]}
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
    selected=list(source.selectedLayers or [])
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
    data={'size':SIZE,'strength':strength,'upm':upm,'master':master.name,'target':target_info,'references':references,'pairs':pairs}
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
    if not is_instance:
        source.newTab('\n'.join('/'+'/'.join(p['names']) for p in report['pairs']))
    print('OptiKern: read-only report:',out)
    print('Preview target:',target_info)
    if is_instance:print('No Edit tab opened: source master is not the interpolated instance.')
    else:print('Edit tab displays EXISTING kerning, not computed results.')
    print('Scaled values are absolute proposed kerning relative to unkerned advances; do not apply if scaled_raster_check is false. Save the source document to persist strengths.')

Glyphs.showMacroWindow()
try:main()
except Exception:
    import traceback
    traceback.print_exc()
