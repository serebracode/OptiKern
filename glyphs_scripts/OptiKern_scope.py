# MenuTitle: OptiKern — Arnheim Kerning Test
# -*- coding: utf-8 -*-
"""Scope-based kerning from zero, representative classes and explicit Apply."""
import builtins,hashlib,json,math,time,uuid
from pathlib import Path
import os,sys
ROOT=Path(os.environ.get('OPTIKERN_ROOT',str(Path(__file__).resolve().parents[1])))
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from GlyphsApp import Glyphs
from AppKit import NSPoint
from PyObjCTools import AppHelper
import vanilla
from glyphs_scripts.OptiKern_preview import ResearchWindow,ROOT,CONTROLLER_KEY
from optikern.scope import PREFIX,select_names,ScopedOutput,kerning_copy
from optikern.font_policy import fixed_pitch_reason
from optikern.settings import RASTER_SIZE as SIZE
from optikern.proofing import SAMPLES
from optikern.eligibility import inventory_policy


def inventory(font,master_id=None):
    rows=[]
    for g in font.glyphs:
        char=None
        if g.unicode:
            try:char=chr(int(g.unicode,16))
            except ValueError:pass
        layer=g.layers[master_id] if master_id else None
        rows.append({'name':g.name,'char':char,'script':str(g.script),'category':str(g.category),
                     'subcategory':str(g.subCategory),'export':bool(g.export),'upm':float(font.upm),
                     'width':float(layer.width) if layer is not None else 1,
                     'direction':int(g.direction) if g.direction is not None else 0,
                     'mark_anchors':bool(layer and any(str(a.name).startswith('_') for a in layer.anchors))})
    return rows


def fingerprint(font,master_id):
    state={'kerning':kerning_copy(font),'glyphs':[],'master':master_id,'upm':float(font.upm),
           'features':[(f.name,str(f.code or ''),bool(f.disabled)) for f in font.features],
           'classes':[(c.name,str(c.code or '')) for c in font.classes],
           'prefixes':[(p.name,str(p.code or '')) for p in font.featurePrefixes]}
    for g in font.glyphs:
        layer=g.layers[master_id]
        if layer is None:
            state['glyphs'].append((g.name,str(g.id),bool(g.export),g.unicode,None));continue
        paths=[(bool(p.closed),[(float(n.position.x),float(n.position.y),str(n.type)) for n in p.nodes]) for p in layer.paths]
        components=[(str(c.componentName),tuple(float(v) for v in c.transform)) for c in layer.components]
        anchors=[(str(a.name),float(a.position.x),float(a.position.y)) for a in layer.anchors]
        state['glyphs'].append((g.name,str(g.id),bool(g.export),g.unicode,g.leftKerningGroup,g.rightKerningGroup,float(layer.width),paths,components,anchors))
    return hashlib.sha256(json.dumps(state,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def prepare_scope(controller):
    source=controller.source;master_id=controller.target.id
    yield {'stage':'snapshot','completed':None,'total':None}
    font=source.copy();controller.snapshot=fingerprint(source,master_id)
    if any(f.name=='kern' and str(f.code or '').strip() and not f.disabled for f in font.features):
        raise ValueError('Custom kern feature code requires review before replacing kerning from zero.')
    names=select_names(inventory(font,master_id))
    master=font.masters[master_id];upm=float(font.upm);scale=SIZE/upm
    widths=[float(g.layers[master_id].width) for g in font.glyphs if g.export and g.layers[master_id] is not None]
    reason=fixed_pitch_reason(widths,font.customParameters['isFixedPitch'])
    if reason:raise ValueError('Fixed-pitch font: '+reason)
    chars={row['char']:row['name'] for row in inventory(font) if row['char']}
    cap=chars.get('H') or chars.get('Н')
    lower=chars.get('n') or chars.get('н') or cap
    if cap is None:raise ValueError('A capital H or Н is required as the spacing reference')
    wanted=sorted(set(names)|{cap,lower});glyphs={};_,skipped=inventory_policy(inventory(font,master_id))
    for index,name in enumerate(wanted):
        yield {'stage':'prepare','completed':index,'total':len(wanted),'names':[name],'yield_to_ui':True}
        g=font.glyphs[name];layer=g.layers[master_id]
        try:
            if layer is None or layer.width<=0:raise ValueError('No positive advance')
            path=layer.completeBezierPath
            if callable(path):path=path()
            if path is None or path.isEmpty():raise ValueError('Empty outline')
            b=path.bounds();x0=math.floor(b.origin.x*scale)-2;x1=math.ceil((b.origin.x+b.size.width)*scale)+2
            bottom=math.floor(min(0,b.origin.y)*scale)-2;top=math.ceil(max(.7*upm,b.origin.y+b.size.height)*scale)+2
            if (x1-x0)*(top-bottom)>250000:raise ValueError('Outline raster too large')
            mask=[];done=0;total=(x1-x0)*(top-bottom)
            for row in range(top-bottom):
                y=(top-row-.5)/scale;line=[]
                for x in range(x0,x1):
                    line.append(int(path.containsPoint_(NSPoint((x+.5)/scale,y))));done+=1
                    if done%256==0:yield {'stage':'prepare','completed':index+done/total,'total':len(wanted),'names':[name]}
                mask.append(line)
            if not any(map(any,mask)):raise ValueError('Empty raster')
            glyphs[name]={'mask':mask,'x':x0,'top':top,'advance':round(layer.width*scale),
                          'category':str(g.category),'left_group':g.leftKerningGroup,'right_group':g.rightKerningGroup,
                          'lower':bool(g.unicode and chr(int(g.unicode,16)).islower())}
            letters=[c for c in layer.components if c.component is not None and c.component.category=='Letter'] if len(layer.paths)==0 else []
            for side,component in (('left',letters[0] if letters else None),('right',letters[-1] if letters else None)):
                if getattr(g,side+'KerningGroup') or component is None:continue
                transform=tuple(float(v) for v in component.transform);base=component.component
                base_layer=base.layers[master_id]
                aligned=(all(abs(a-b)<1e-6 for a,b in zip(transform[:4],(1,0,0,1))) and abs(transform[5])<1e-6)
                metric=transform[4] if side=='left' else layer.width-transform[4]-base_layer.width
                if aligned and abs(metric)<1e-6:
                    glyphs[name][side+'_inherit']=getattr(base,side+'KerningGroup') or base.name
        except ValueError as exc:
            if name in (cap,lower):raise
            skipped.append({'names':[name],'reason':str(exc)})
    names=[n for n in names if n in glyphs]
    if not names:raise ValueError('No usable outlines in this scope')
    yield {'stage':'prepare','completed':len(wanted),'total':len(wanted)}
    data={'size':SIZE,'upm':upm,'strength':controller.strength,'prefix':PREFIX,'glyphs':glyphs,
          'scope_names':names,'references':{'cap':cap,'lower':lower},'skipped':skipped,
          'target':{'name':str(master.name),'master_id':master_id}}
    return data,font,master_id


class ScopeWindow(ResearchWindow):
    worker_module='experiments.scope_worker'
    worker_timeout=86400
    worker_process_group=True
    interface_version=8

    def __init__(self,source):
        self.source=source;self.target=source.selectedFontMaster;self.job=None;self.closed=False
        self.output=None;self.output_font=None;self.test_tab=None;self.cached_data=None;self.cached_report=None
        self.strength=35;self.snapshot=None;self.preview_snapshot=None;self.applied=False
        self.multi_master=len(source.masters)>1
        self.offset=32 if self.multi_master else 0
        self.idle_height=218+self.offset
        self.w=vanilla.FloatingWindow((380,self.idle_height),'OptiKern')
        self.w.font=vanilla.TextBox((12,10,-12,20),str(source.familyName))
        self.w.scopeLabel=vanilla.TextBox((12,32,-12,16),'Whole font · kerning from zero',sizeStyle='small')
        self.w.masterLabel=vanilla.TextBox((12,60,58,18),'Master',sizeStyle='small')
        self.w.target=vanilla.PopUpButton((76,54,-12,25),[str(m.name) for m in source.masters],callback=self.switch)
        self.w.target.set(next(i for i,m in enumerate(source.masters) if m.id==self.target.id))
        self.w.masterLabel.show(self.multi_master);self.w.target.show(self.multi_master)
        y=self.offset
        self.w.calculate=vanilla.Button((12,62+y,170,28),'Calculate',callback=self.calculate)
        self.w.cancel=vanilla.Button((12,62+y,170,28),'Cancel',callback=self.cancel)
        self.w.cancel.show(False)
        self.w.apply=vanilla.Button((-182,62+y,170,28),'Apply',callback=self.apply_source)
        self.w.apply.enable(False)
        self.w.strengthLabel=vanilla.TextBox((12,108+y,66,20),'Strength',sizeStyle='small')
        self.w.slider=vanilla.Slider((78,102+y,-70,25),minValue=0,maxValue=100,value=35,continuous=False,callback=self.slide)
        self.w.amount=vanilla.EditText((-62,104+y,38,22),'35',continuous=False,callback=self.edit)
        self.w.percent=vanilla.TextBox((-21,108+y,12,18),'%',sizeStyle='small')
        self.w.compare=vanilla.SegmentedButton((12,140+y,-12,21),
            [dict(title='No kerning',width=178),dict(title='Model',width=178)],sizeStyle='regular',callback=self.compare)
        self.w.compare.set(1);self.w.compare.enable(False)
        self.w.status=vanilla.TextBox((12,176+y,-12,34),'Ready to calculate the whole font.',sizeStyle='small')
        self.w.progress=vanilla.ProgressBar((12,220+y,-52,12),minValue=0,maxValue=100)
        self.w.progressValue=vanilla.TextBox((-45,216+y,34,18),'0%',sizeStyle='small')
        self.w.activity=vanilla.ProgressBar((12,241+y,16,16),isIndeterminate=True,progressStyle='spinning')
        self.w.detail=vanilla.TextBox((34,240+y,-84,30),'',sizeStyle='small')
        self.w.elapsed=vanilla.TextBox((-78,240+y,66,18),'',sizeStyle='small')
        self.w.results=vanilla.TextEditor((0,0,1,1),'',readOnly=True)
        self.w.results.show(False)
        for name in ('progress','progressValue','activity','detail','elapsed'):getattr(self.w,name).show(False)
        self.w.bind('close',self.close);self.w.open()

    def valid_target(self):
        return self.source_open() and any(m.id==self.target.id for m in self.source.masters)

    def set_status(self,message):
        super().set_status(message)
        if not self.closed:self.w.status._nsObject.setToolTip_(message)

    def reset_results(self,message='Calculate kerning for the whole font.'):
        self.cached_data=None;self.cached_report=None;self.output=None;self.applied=False
        self.w.apply.enable(False);self.w.compare.enable(False)
        self.compact()
        for name in ('progress','progressValue','activity','detail','elapsed','results'):getattr(self.w,name).show(False)
        self.set_status(message)

    def switch(self,sender=None):
        self.stop_job();self.target=self.source.masters[self.w.target.get()];self.reset_results()

    def calculate(self,sender=None):
        if not self.valid_target():self.set_status('Source master is closed. Reopen OptiKern.');return
        self.stop_job();self.reset_results('Preparing scope…')
        job={'process':None,'steps':prepare_scope(self),'started':time.monotonic()}
        self.job=job;self.busy();AppHelper.callLater(.02,self.prepare_step,job)

    def compact(self):
        for name in ('progress','progressValue','activity','detail','elapsed','results'):getattr(self.w,name).show(False)
        self.w.setPosSize((*self.w.getPosSize()[:3],self.idle_height))

    def fail_job(self,job,exc):
        if self.closed or self.job is not job:return
        self.stop_job();self.compact();self.set_status(str(exc)[:180])

    def busy(self):
        self.w.progress.set(0);self.w.progressValue.set('0%')
        self.w.detail.set('Preparing…');self.w.elapsed.set('')
        self.w.setPosSize((*self.w.getPosSize()[:3],280+self.offset))
        for name in ('progress','progressValue','activity','detail','elapsed'):getattr(self.w,name).show(True)
        self.w.activity.start();self.w.cancel.show(True);self.w.cancel.enable(True);self.w.calculate.show(False)
        self.w.calculate.enable(False);self.w.apply.enable(False);self.w.compare.enable(False)
        self.w.results.set('')

    def stop_job(self):
        super().stop_job()
        if not self.closed:
            self.w.cancel.show(False);self.w.calculate.show(True)

    def store(self,value):
        if not math.isfinite(value) or not 0<=value<=100:raise ValueError('Strength must be 0–100')
        self.strength=value;self.w.slider.set(value);self.w.amount.set('%g'%value)
        self.stop_job()
        if self.cached_data is None:self.compact();self.set_status('Strength set. Press Calculate.');return
        data={**self.cached_data,'strength':value,'rescale_report':self.cached_report}
        job={'process':None,'steps':None,'started':time.monotonic(),'rescale':True}
        self.job=job;self.busy()
        try:self.launch_worker(job,data,self.output_font,self.target.id)
        except Exception as exc:self.fail_job(job,exc)

    def edit(self,sender):
        try:self.store(float(sender.get()))
        except (ValueError,TypeError):sender.set('%g'%self.strength)

    def cancel(self,sender=None):
        self.stop_job();self.compact()
        if self.cached_report is None:self.reset_results('Calculation cancelled.');return
        self.strength=self.cached_report['strength']
        self.w.slider.set(self.strength);self.w.amount.set('%g'%self.strength)
        self.w.compare.enable(True);self.w.apply.enable(not self.applied)
        self.set_status('Cancelled. Previous result retained.')

    def poll(self,job):
        if self.closed or self.job is not job:return
        if not self.valid_target():self.stop_job();self.reset_results('Source closed.');return
        self.show_progress(job,job['mailbox'].take())
        code=job['process'].poll()
        if code is None:
            if time.monotonic()>job['deadline']:self.fail_job(job,RuntimeError('Calculation timed out'))
            else:AppHelper.callLater(.15,self.poll,job)
            return
        try:
            if code:
                job['err'].seek(0);raise RuntimeError(job['err'].read() or 'Worker failed')
            report=json.loads(job['out'].read_text())
            if job.get('rescale') and self.output:self.output.restore()
            self.output_font=job['test_font']
            if not job.get('rescale'):self.test_tab=None
            self.cached_data={k:v for k,v in job['data'].items() if k!='rescale_report'}
            self.cached_report=report;self.applied=False
            self.output=ScopedOutput(self.output_font,job['master_id'],report)
            self.w.progress.set(100);self.w.progressValue.set('100%')
            self.w.compare.enable(True);self.w.compare.set(1);self.w.apply.enable(True)
            rejected=sum(bool(r.get('force_zero') or r.get('error') or r.get('boundary') or not r.get('scaled_raster_check')) for r in report['pairs'])
            self.w.results.set('%d glyphs · %d × %d classes\n%d class pairs · %d held at zero for review\nClasses: %s · representative estimates; full-outline clearance guard'%(
                len(report['classes']['glyphs']),len(report['classes']['right']),len(report['classes']['left']),
                len(report['pairs']),rejected,PREFIX))
            folder=Path.home()/'Library'/'Application Support'/'OptiKern'/'reports';folder.mkdir(parents=True,exist_ok=True)
            (folder/('scope-'+uuid.uuid4().hex+'.json')).write_text(json.dumps(report,ensure_ascii=False,allow_nan=False))
            self.compare()
            self.set_status('%d glyphs · %d × %d classes · %d held for review'% (len(report['classes']['glyphs']),len(report['classes']['right']),len(report['classes']['left']),rejected))
            self.compact()
        except Exception as exc:self.compact();self.set_status(str(exc)[:180]);self.w.results.set(str(exc))
        finally:self.stop_job()

    def compare(self,sender=None):
        if self.cached_report is None:return
        if self.output:self.output.restore()
        report=self.cached_report
        if self.w.compare.get()==0:
            report={**report,'pairs':[]}
        self.output=ScopedOutput(self.output_font,self.target.id,report);self.output.apply()
        if not any(f==self.output_font for f in Glyphs.fonts):
            self.output_font.familyName=str(self.source.familyName)+' OptiKern Test';self.output_font.show()
        if self.test_tab is None or not any(t==self.test_tab for t in self.output_font.tabs):
            selected=set(report['classes']['glyphs'])
            chars={row['char'] for row in inventory(self.output_font) if row['name'] in selected and row['char']}
            text=''.join(c for c in SAMPLES[0][1] if c in chars or c.isspace()).strip()
            if not text:text=''.join('/'+n for n in report['classes']['glyphs'])
            self.test_tab=self.output_font.newTab(text)
        self.test_tab.masterIndex=next(i for i,m in enumerate(self.output_font.masters) if m.id==self.target.id)
        self.test_tab.graphicView().setDoKerning_(True);self.test_tab.redraw()
        self.preview_snapshot=fingerprint(self.output_font,self.target.id)

    def apply_source(self,sender=None):
        if self.cached_report is None or self.job:return
        if not self.valid_target():self.set_status('Source master is no longer available.');return
        if fingerprint(self.source,self.target.id)!=self.snapshot:
            self.set_status('Source changed. Calculate again before Apply.');return
        if fingerprint(self.output_font,self.target.id)!=self.preview_snapshot:
            self.set_status('Test geometry or kerning changed. Recalculate before Apply.');return
        folder=Path.home()/'Library'/'Application Support'/'OptiKern'/'backups';folder.mkdir(parents=True,exist_ok=True)
        backup=folder/('before-apply-'+uuid.uuid4().hex+'.glyphs')
        try:
            self.source.save(str(backup),makeCopy=True)
            output=ScopedOutput(self.source,self.target.id,self.cached_report);output.apply()
            if self.source.currentTab is not None:self.source.currentTab.redraw()
            self.snapshot=fingerprint(self.source,self.target.id)
            self.applied=True;self.w.apply.enable(False)
            self.set_status('Applied to source. Save the source font to keep changes.')
        except Exception as exc:self.set_status('Apply failed: '+str(exc))


def main():
    source=Glyphs.font
    if source is None:raise RuntimeError('Open a source font first')
    old=getattr(builtins,CONTROLLER_KEY,None)
    if old is not None and not old.closed:
        if source in (old.source,getattr(old,'output_font',None)) and getattr(old,'interface_version',0)==8:
            old.w.getNSWindow().makeKeyAndOrderFront_(None);return
        old.w.close()
    controller=ScopeWindow(source);setattr(builtins,CONTROLLER_KEY,controller)


if __name__=='__main__':
    try:main()
    except Exception:
        Glyphs.showMacroWindow()
        import traceback
        traceback.print_exc()
