# MenuTitle: OptiKern — Arnheim Kerning Test
# -*- coding: utf-8 -*-
"""Arnheim-inspired field kerning: native preview on a separate test font."""
import os,json,math,tempfile,subprocess,time,builtins
from pathlib import Path
from datetime import datetime
from GlyphsApp import Glyphs, INSTANCETYPESINGLE
from AppKit import NSPoint
from PyObjCTools import AppHelper
import vanilla

# If installed outside the clone, point this to the cloned repository.
ROOT=Path(os.environ.get('OPTIKERN_ROOT',str(Path(__file__).resolve().parents[1])))
PYTHON=ROOT/'.venv'/'bin'/'python'
import sys
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from optikern.test_output import TestOutput
from optikern.font_policy import fixed_pitch
from optikern.settings import RASTER_SIZE, DEFAULT_STRENGTH, MOVEMENT_WEIGHT

SIZE=RASTER_SIZE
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


def build_job(source,target,strength,is_instance,return_font=False):
    master=target if not is_instance else source.selectedFontMaster
    if not PYTHON.is_file():raise RuntimeError('Create the research venv: '+str(PYTHON))
    if is_instance:
        # Interpolate once. Never modify the source masters or their kerning.
        font=target.interpolatedFont
        if font is None or len(font.masters)!=1:
            raise RuntimeError('Instance interpolation did not yield one master')
        master=font.masters[0]
    else:
        font=source
    widths=[float(g.layers[master.id].width) for g in font.glyphs
            if g.export and g.layers[master.id] is not None]
    declared=font.customParameters['isFixedPitch']
    if fixed_pitch(widths,declared):
        raise ValueError('Fixed-pitch font: preserve advances; optical kerning is not applied.')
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
    data={'size':SIZE,'movement_weight':MOVEMENT_WEIGHT,'strength':strength,'upm':upm,'master':master.name,'target':target_info,'references':references,'pairs':pairs}
    return (data,font) if return_font else data

# Keep a single controller alive after the script returns. No editor callbacks
# or globally floating panel; the source document is explicit and never follows focus.
CONTROLLER_KEY='_optikern_research_window_v2'


class ResearchWindow:
    def __init__(self, source):
        self.source=source
        self.targets=[]
        self.target=None
        self.job=None
        self.output=None
        self.output_font=None
        self.test_tab=None
        self.closed=False
        self.w=vanilla.Window((510,390),'OptiKern — Arnheim Test',
                              minSize=(470,350))
        self.w.font=vanilla.TextBox((14,12,-14,18),str(source.familyName))
        self.w.targetLabel=vanilla.TextBox((14,43,82,20),'Instance')
        self.w.target=vanilla.PopUpButton((96,40,-96,25),[],callback=self.switch)
        self.w.refresh=vanilla.Button((-84,40,-14,25),'Refresh',callback=self.refresh)
        self.w.axis=vanilla.TextBox((96,71,-14,20),'')
        self.w.strengthLabel=vanilla.TextBox((14,104,82,20),'Strength')
        self.w.slider=vanilla.Slider((96,100,-83,25),minValue=0,maxValue=100,
                                     value=35,continuous=False,callback=self.slide)
        self.w.amount=vanilla.EditText((-76,101,43,22),'35',continuous=False,
                                      callback=self.edit)
        self.w.percent=vanilla.TextBox((-29,104,15,20),'%')
        self.w.scale=vanilla.TextBox((96,132,-14,18),'0% = no kern · 100% = full model')
        self.w.calculate=vanilla.Button((14,163,120,28),'Calculate',callback=self.calculate)
        self.w.cancel=vanilla.Button((142,163,70,28),'Cancel',callback=self.cancel)
        self.w.model=vanilla.Button((220,163,120,28),'Model preview',callback=self.preview_model)
        self.w.original=vanilla.Button((348,163,-14,28),'Original',callback=self.preview_original)
        self.w.model.enable(False)
        self.w.original.enable(False)
        self.w.status=vanilla.TextBox((14,199,-14,20),'')
        self.w.results=vanilla.TextEditor((14,226,-14,-34),'',readOnly=True)
        self.w.footer=vanilla.TextBox((14,-26,-14,17),
                                      'Preview opens a separate test font · Source kerning preserved',
                                      sizeStyle='small')
        self.w.bind('close',self.close)
        self.w.cancel.enable(False)
        self.refresh()
        self.w.open()

    def source_open(self):
        return not self.closed and any(f==self.source for f in Glyphs.fonts)

    def set_status(self,message):
        if not self.closed:self.w.status.set(message)

    def reset_results(self,message='Not calculated for this selection.'):
        self.output=None
        self.w.model.enable(False)
        self.w.original.enable(False)
        self.w.results.set('')
        self.set_status(message)

    def refresh(self,sender=None):
        self.stop_job()
        if not self.source_open():
            self.target=None
            self.targets=[]
            self.w.target.setItems([])
            self.w.calculate.enable(False)
            self.w.slider.enable(False)
            self.w.amount.enable(False)
            self.reset_results('Source font closed. Reopen the tool for another font.')
            return
        old=self.target
        instances=[(i,True) for i in self.source.instances if i.type==INSTANCETYPESINGLE]
        masters=[(m,False) for m in self.source.masters]
        self.targets=instances+masters
        labels=[('Instance: ' if is_instance else 'Master: ')+str(t.name)
                +'  ['+', '.join('%g'%float(v) for v in t.axes)+']'
                for t,is_instance in self.targets]
        self.w.target.setItems(labels)
        index=next((i for i,(t,_) in enumerate(self.targets) if t==old),None)
        if index is None:
            current=self.source.selectedFontMaster
            index=next((i for i,(t,b) in enumerate(self.targets) if not b and t==current),0)
            if instances:index=0
        if self.targets:
            self.w.target.set(index)
            self.switch()
        else:
            self.target=None
            self.w.calculate.enable(False)
            self.w.slider.enable(False)
            self.w.amount.enable(False)
            self.reset_results('No available masters or static instances.')

    def switch(self,sender=None):
        self.stop_job()
        index=self.w.target.get()
        if not self.source_open() or index<0 or index>=len(self.targets):
            self.target=None
            self.w.calculate.enable(False)
            self.reset_results('Refresh target list.')
            return
        self.target,self.is_instance=self.targets[index]
        value=saved_strength(self.target)
        self.w.slider.set(value)
        self.w.amount.set('%g'%value)
        coords=', '.join('%g'%float(v) for v in self.target.axes)
        self.w.axis.set('Internal coordinates: '+(coords or '—'))
        self.w.calculate.enable(True)
        self.w.slider.enable(True)
        self.w.amount.enable(True)
        self.reset_results()

    def valid_target(self):
        if not self.source_open() or self.target is None:return False
        candidates=self.source.instances if self.is_instance else self.source.masters
        return any(t==self.target for t in candidates)

    def store(self,value):
        if not self.valid_target():
            self.set_status('Target no longer exists. Refresh the list.')
            return
        if not math.isfinite(value) or not 0<=value<=100:
            raise ValueError('Strength must be between 0 and 100')
        self.stop_job()
        self.target.userData[PROFILE_KEY]=value
        self.w.slider.set(value)
        self.w.amount.set('%g'%value)
        self.reset_results('Strength saved. Calculate to update preview.')

    def slide(self,sender):
        self.store(float(round(sender.get())))

    def edit(self,sender):
        try:self.store(float(sender.get()))
        except (ValueError,TypeError):
            if self.target is not None:sender.set('%g'%saved_strength(self.target))
            self.set_status('Enter a strength between 0 and 100.')

    def calculate(self,sender):
        if not self.valid_target():
            self.set_status('Target no longer exists. Refresh the list.')
            return
        self.stop_job()
        self.reset_results('Preparing geometry…')
        tmp=None
        err=None
        try:
            if not PYTHON.is_file():raise RuntimeError('Create the research venv: '+str(PYTHON))
            strength=saved_strength(self.target)
            data,geometry_font=build_job(self.source,self.target,strength,self.is_instance,return_font=True)
            # Snapshot the SAME geometry that was rasterized. Later source edits
            # cannot cause old values to be applied to a different master/font.
            test_font=geometry_font.copy()
            test_master_id=(test_font.masters[0].id if self.is_instance else self.target.id)
            tmp=tempfile.TemporaryDirectory()
            inp=Path(tmp.name)/'input.json'
            out=Path(tmp.name)/'output.json'
            inp.write_text(json.dumps(data))
            env=os.environ.copy()
            env['OPENBLAS_NUM_THREADS']='1'
            env['OMP_NUM_THREADS']='1'
            err=open(Path(tmp.name)/'stderr.log','w+')
            process=subprocess.Popen([str(PYTHON),'-m','experiments.glyphs_worker',
                                       str(inp),str(out)],cwd=str(ROOT),env=env,
                                      stdout=subprocess.DEVNULL,stderr=err)
            job={'process':process,'tmp':tmp,'out':out,'err':err,
                 'test_font':test_font,'master_id':test_master_id,
                 'deadline':time.monotonic()+300}
            self.job=job
            self.w.cancel.enable(True)
            self.set_status('Calculating '+str(self.target.name)+'…')
            AppHelper.callLater(.15,self.poll,job)
        except Exception as exc:
            if self.job is not None:self.stop_job()
            else:
                if err is not None:err.close()
                if tmp is not None:tmp.cleanup()
            self.set_status('Calculation failed; see report.')
            self.w.results.set(str(exc))

    def poll(self,job):
        # A cancelled or superseded job can never publish stale results.
        if self.closed or self.job is not job:return
        process=job['process']
        if not self.valid_target():
            self.stop_job()
            self.reset_results('Target closed or removed. Refresh.')
            return
        code=process.poll()
        if code is None:
            if time.monotonic()>=job['deadline']:
                self.stop_job()
                self.set_status('Calculation timed out.')
            else:AppHelper.callLater(.15,self.poll,job)
            return
        try:
            if code:
                job['err'].seek(0)
                raise RuntimeError(job['err'].read() or 'Worker failed')
            report=json.loads(job['out'].read_text())
            folder=Path.home()/'Library'/'Application Support'/'OptiKern'/'reports'
            folder.mkdir(parents=True,exist_ok=True)
            out=folder/('preview-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
            out.write_text(json.dumps(report,ensure_ascii=False,indent=2))
            try:
                self.output=TestOutput(job['test_font'],job['master_id'],report)
                self.output_font=job['test_font']
                self.test_tab=None
                self.w.model.enable(True)
                self.w.original.enable(True)
            except ValueError:
                self.output=None
            lines=[str(report.get('target',{}).get('name',''))+' · %g%%'%report['strength'],
                   'Pair    Proposed    Raw    Raster check']
            for row in report['pairs']:
                name=' / '.join(row['names'])
                if 'error' in row:lines.append(name+'    '+row['error'])
                else:
                    check='OK' if row['scaled_raster_check'] else 'REVIEW'
                    if row.get('boundary'):check+=' · search limit'
                    lines.append('%s    %+.2f    %+.2f    %s'%(name,row['value'],row['raw_value'],check))
            lines.extend(['','Absolute values from unkerned advances.','JSON: '+str(out)])
            self.w.results.set('\n'.join(lines))
            self.set_status('%d pairs · %s'%(len(report['pairs']),str(self.target.name)))
        except Exception as exc:
            self.set_status('Calculation failed; see report.')
            self.w.results.set(str(exc))
        finally:self.stop_job()

    def show_test_font(self):
        if self.output is None:raise ValueError('Calculate eligible pairs first')
        font=self.output_font
        if not any(f==font for f in Glyphs.fonts):
            font.familyName=str(self.source.familyName)+' OptiKern Test'
            font.show()
        if self.test_tab is None or not any(t==self.test_tab for t in font.tabs):
            text='\n'.join('/'+left+'/'+right for left,right,_ in self.output.rows)
            self.test_tab=font.newTab(text)
        self.test_tab.masterIndex=next(i for i,m in enumerate(font.masters) if m.id==self.output.master_id)
        if "kern" not in self.test_tab.features: self.test_tab.features.append("kern")
        self.test_tab.redraw()
        return font

    def preview_model(self,sender=None):
        try:
            self.output.apply()
            self.show_test_font()
            self.set_status('Model kerning in separate test font. Save it to retain results.')
        except Exception as exc:self.set_status(str(exc))

    def preview_original(self,sender=None):
        try:
            self.output.restore()
            self.show_test_font()
            self.set_status('Original kerning restored in test font.')
        except Exception as exc:self.set_status(str(exc))

    def stop_job(self):
        job=self.job
        self.job=None
        if job is not None:
            proc=job['process']
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            job['err'].close()
            job['tmp'].cleanup()
        if not self.closed:self.w.cancel.enable(False)

    def cancel(self,sender):
        self.stop_job()
        self.reset_results('Calculation cancelled.')

    def close(self,sender):
        self.closed=True
        self.stop_job()
        if getattr(builtins,CONTROLLER_KEY,None) is self:
            delattr(builtins,CONTROLLER_KEY)


def main():
    source=Glyphs.font
    if source is None:raise RuntimeError('Open a font first')
    old=getattr(builtins,CONTROLLER_KEY,None)
    if old is not None and not old.closed:
        if old.source==source:
            old.w.getNSWindow().makeKeyAndOrderFront_(None)
            return
        old.w.close()
    controller=ResearchWindow(source)
    setattr(builtins,CONTROLLER_KEY,controller)


try:main()
except Exception:
    Glyphs.showMacroWindow()
    import traceback
    traceback.print_exc()
