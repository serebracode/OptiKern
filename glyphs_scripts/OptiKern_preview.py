# MenuTitle: OptiKern — Arnheim Kerning Test
# -*- coding: utf-8 -*-
"""Arnheim-inspired field kerning: native preview on a separate test font."""
import os,json,math,tempfile,subprocess,time,builtins,threading,signal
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
from optikern.font_policy import fixed_pitch_reason
from optikern.settings import RASTER_SIZE, DEFAULT_STRENGTH, MOVEMENT_WEIGHT
from optikern.progress import ProgressMailbox,read_progress
from optikern.proofing import proof_pairs,SAMPLES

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


def prepare_job(source,target,strength,is_instance,proof_text=None,allowed_names=None,raster_kind="binary",coverage_samples=8,coverage_antialias=False,verify_precision=False):
    """Yield short main-thread preparation steps, returning a frozen font/job."""
    if not PYTHON.is_file():raise RuntimeError('Create the research venv: '+str(PYTHON))
    if raster_kind not in ('binary','coverage'):raise ValueError('Unknown raster representation')
    selected_layers=source.selectedLayers or []
    selected=[layer.parent.name for layer in selected_layers] if len(selected_layers)==2 else []
    candidates=(proof_pairs(proof_text) if proof_text is not None else list(CUSTOM_PAIRS) if CUSTOM_PAIRS else
                [tuple(selected)] if len(selected)==2 else [tuple(p) for p in DEFAULT])
    target_info={'kind':'instance' if is_instance else 'master','name':str(target.name),
                 'axes':[float(v) for v in target.axes]}
    yield {'stage':'snapshot','completed':None,'total':None}
    # Glyphs objects stay on the main thread. Freeze geometry before yielding
    # during rasterization, so edits/focus changes cannot mix source versions.
    if is_instance:
        font=target.interpolatedFont
        if font is None or len(font.masters)!=1:
            raise RuntimeError('Instance interpolation did not yield one master')
        master=font.masters[0]
    else:
        font=source.copy()
        master=font.masters[target.id]
    upm=float(font.upm);scale=SIZE/upm
    if callable(allowed_names):allowed_names=set(allowed_names(font,master.id))
    widths=[];cmap={};glyph_count=len(font.glyphs)
    for index,g in enumerate(font.glyphs,1):
        layer=g.layers[master.id]
        if g.export and layer is not None:widths.append(float(layer.width))
        if g.unicode:
            try:cmap[chr(int(g.unicode,16))]=g
            except ValueError:pass
        if index%64==0 or index==glyph_count:
            yield {'stage':'inventory','completed':index,'total':glyph_count}
    reason=fixed_pitch_reason(widths,font.customParameters['isFixedPitch'])
    if reason:raise ValueError('Fixed-pitch font (%s): preserve advances; optical kerning is not applied.'%reason)
    total=len(candidates)+2

    def lookup(key):
        if len(key)==1 and key in cmap:return cmap[key]
        return font.glyphs[key]

    def item(ga,gb,reference,unit):
        yield {'stage':'prepare','completed':unit,'total':total,'names':[ga.name,gb.name],'yield_to_ui':True}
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
        if raster_kind=='coverage':
            from coverage_raster import raster_coverage
            from AppKit import NSAffineTransform
            masks=[]
            for path,offset in zip(paths,offsets):
                p=path.copy();transform=NSAffineTransform.transform();transform.translateXBy_yBy_(offset,0);p.transformUsingAffineTransform_(transform)
                masks.append(raster_coverage(p,scale,x0,y0,x1-x0,y1-y0,coverage_samples,antialias=coverage_antialias))
            levels={}
            if verify_precision:
                for level in (4,8,16):
                    if level==coverage_samples:levels[str(level)]=masks;continue
                    images=[]
                    for path,offset in zip(paths,offsets):
                        p=path.copy();transform=NSAffineTransform.transform();transform.translateXBy_yBy_(offset,0);p.transformUsingAffineTransform_(transform)
                        images.append(raster_coverage(p,scale,x0,y0,x1-x0,y1-y0,level,antialias=coverage_antialias))
                    levels[str(level)]=images
            yield {'stage':'prepare','completed':unit+1,'total':total,'names':[ga.name,gb.name]}
            return {'names':[ga.name,gb.name],'reference':reference,'band':[y1-round(.7*SIZE),y1],'masks':masks,'coverage_levels':levels}
        masks=[];done=0;pixels=2*(x1-x0)*(y1-y0)
        for p,o in zip(paths,offsets):
            mask=[]
            for row in range(y1-y0):
                y=(y1-row-.5)/scale;line=[]
                for x in range(x0,x1):
                    line.append(int(p.containsPoint_(NSPoint((x+.5)/scale-o,y))))
                    done+=1
                    if done%256==0:
                        yield {'stage':'prepare','completed':unit+done/pixels,'total':total,
                               'names':[ga.name,gb.name]}
                mask.append(line)
            if not any(map(any,mask)):raise ValueError('Empty raster')
            masks.append(mask)
        yield {'stage':'prepare','completed':unit+1,'total':total,'names':[ga.name,gb.name]}
        return {'names':[ga.name,gb.name],'reference':reference,'band':[y1-round(.7*SIZE),y1],'masks':masks}

    def ref(keys,fallback,unit):
        gs=[lookup(k) for k in keys]
        if not all(gs):gs=[lookup(k) for k in fallback]
        if not all(gs):return None
        return (yield from item(*gs,'cap',unit))

    cap=yield from ref(CAP_REFERENCE,('Н','Н'),0)
    if cap is None:raise RuntimeError('This test needs H or Cyrillic Н as a capital spacing reference.')
    lower=yield from ref(LOWER_REFERENCE,('н','н'),1)
    if lower is None:
        lower=cap
        print('No lower reference; using cap reference explicitly')
        yield {'stage':'prepare','completed':2,'total':total}
    pairs=[];skipped=[];seen=set()
    for index,(ka,kb) in enumerate(candidates,2):
        ga,gb=lookup(ka),lookup(kb)
        if ga is None or gb is None:
            print('Skipped missing:',ka,kb)
            skipped.append({'names':[ka,kb],'reason':'Glyph missing from this font'})
            yield {'stage':'prepare','completed':index+1,'total':total}
            continue
        if allowed_names is not None and (ga.name not in allowed_names or gb.name not in allowed_names):
            skipped.append({'names':[ga.name,gb.name],'reason':'Not eligible for this optical pair model'})
            yield {'stage':'prepare','completed':index+1,'total':total}
            continue
        def lower_case(g):
            try:return chr(int(g.unicode,16)).islower()
            except (ValueError,TypeError):return False
        reference='lower' if lower_case(ga) and lower_case(gb) else 'cap'
        names=(ga.name,gb.name)
        if names in seen:
            yield {'stage':'prepare','completed':index+1,'total':total}
            continue
        seen.add(names)
        try:pairs.append((yield from item(ga,gb,reference,index)))
        except Exception as exc:
            print('Skipped',ga.name,gb.name,exc)
            skipped.append({'names':[ga.name,gb.name],'reason':str(exc)})
            yield {'stage':'prepare','completed':index+1,'total':total}
    if not pairs:raise RuntimeError('No usable pair outlines')
    data={'verify_precision':verify_precision,'raster_kind':raster_kind,'coverage_samples':coverage_samples if raster_kind=='coverage' else None,'coverage_antialias':coverage_antialias if raster_kind=='coverage' else None,'size':SIZE,'movement_weight':MOVEMENT_WEIGHT,'strength':strength,'upm':upm,
          'master':master.name,'target':target_info,'references':{'cap':cap,'lower':lower},'pairs':pairs,'skipped':skipped,'proof_text':proof_text}
    return data,font,master.id


# Keep a single controller alive after the script returns. No editor callbacks
# The source document is explicit and never follows editor focus.
CONTROLLER_KEY='_optikern_research_window_v2'


class ResearchWindow:
    def __init__(self, source):
        self.interface_version=7
        self.source=source
        self.targets=[]
        self.target=None
        self.job=None
        self.output=None
        self.output_font=None
        self.test_tab=None
        self.closed=False
        self.w=vanilla.FloatingWindow((550,620),'OptiKern — Arnheim Test',
                              minSize=(510,398))
        self.w.font=vanilla.TextBox((14,12,-14,18),str(source.familyName))
        self.w.targetLabel=vanilla.TextBox((14,43,82,20),'Target')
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
        self.w.proofLabel=vanilla.TextBox((14,165,82,20),'Proof text')
        self.w.sample=vanilla.PopUpButton((96,160,180,25),[name for name,_ in SAMPLES],callback=self.choose_sample)
        self.w.fromTab=vanilla.Button((-138,160,-14,25),'From active tab',callback=self.from_tab)
        self.w.proof=vanilla.TextEditor((14,194,-14,100),SAMPLES[0][1],callback=self.proof_changed)
        self.w.calculate=vanilla.Button((14,306,120,28),'Calculate',callback=self.calculate)
        self.w.cancel=vanilla.Button((142,306,70,28),'Cancel',callback=self.cancel)
        self.w.model=vanilla.Button((220,306,120,28),'Model preview',callback=self.preview_model)
        self.w.original=vanilla.Button((348,306,-14,28),'Original',callback=self.preview_original)
        self.w.model.enable(False)
        self.w.original.enable(False)
        self.w.status=vanilla.TextBox((14,342,-14,20),'')
        self.w.progress=vanilla.ProgressBar((14,370,-58,16),minValue=0,maxValue=100)
        self.w.progressValue=vanilla.TextBox((-50,367,38,20),'0%',sizeStyle='small')
        self.w.activity=vanilla.ProgressBar((14,394,16,16),isIndeterminate=True,progressStyle='spinning')
        self.w.detail=vanilla.TextBox((38,392,-108,20),'',sizeStyle='small')
        self.w.elapsed=vanilla.TextBox((-96,392,82,20),'',sizeStyle='small')
        self.w.results=vanilla.TextEditor((14,422,-14,-34),'',readOnly=True)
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

    def show_calculation(self,visible):
        self.w.getNSWindow().setContentMinSize_((510,580 if visible else 398))
        for name in ('progress','progressValue','detail','elapsed','results'):
            getattr(self.w,name).show(visible)
        x,y,width,height=self.w.getPosSize()
        if visible:
            self.w.setPosSize((x,y,width,max(620,getattr(self,'expanded_height',620))))
            self.w.results.setPosSize((14,422,-14,-34))
        else:
            self.w.activity.show(False)
            self.expanded_height=max(620,height)
            # Keep a valid hidden editor frame while the window is compact.
            self.w.results.setPosSize((14,422,-14,140))
            self.w.setPosSize((x,y,width,398))

    def reset_results(self,message='Ready. Press Calculate.'):
        self.output=None
        self.cached_data=None
        self.cached_report=None
        self.w.model.enable(False)
        self.w.original.enable(False)
        self.w.results.set('')
        self.w.progress.set(0)
        self.w.progressValue.set('0%')
        self.w.detail.set('')
        self.w.elapsed.set('')
        self.show_calculation(False)
        self.set_status(message)

    def proof_changed(self,sender=None):
        self.stop_job()
        self.reset_results('Text changed. Press Calculate.')

    def choose_sample(self,sender):
        self.w.proof.set(SAMPLES[sender.get()][1])
        self.proof_changed()

    def from_tab(self,sender=None):
        font=Glyphs.font
        if font not in (self.source,self.output_font) or font.currentTab is None:
            self.set_status('Open a text tab in the source or test font first.')
            return
        self.w.proof.set(str(font.currentTab.text))
        self.proof_changed()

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
        if self.cached_data is not None and self.cached_report is not None:
            self.rescale_preview(value)
        else:self.reset_results('Strength saved. Press Calculate.')

    def rescale_preview(self,value):
        self.stop_job()
        data={**self.cached_data,'strength':value,'rescale_report':self.cached_report}
        job={'process':None,'steps':None,'started':time.monotonic(),'rescale':True}
        self.job=job
        self.show_calculation(True)
        self.w.activity.show(True);self.w.activity.start()
        self.w.cancel.enable(True);self.w.calculate.enable(False)
        self.w.model.enable(False);self.w.original.enable(False)
        try:self.launch_worker(job,data,self.output_font,self.output_master_id)
        except Exception as exc:self.fail_job(job,exc)

    def slide(self,sender):
        self.store(float(round(sender.get())))

    def edit(self,sender):
        try:self.store(float(sender.get()))
        except (ValueError,TypeError):
            if self.target is not None:sender.set('%g'%saved_strength(self.target))
            self.set_status('Enter a strength between 0 and 100.')

    def show_progress(self,job,event=None):
        if self.closed or self.job is not job:return
        if event is not None:job['last_progress']=event
        event=job.get('last_progress',{'stage':'snapshot'})
        stage=event.get('stage')
        labels={'snapshot':'Creating font snapshot','inventory':'Reading glyphs',
                'prepare':'Preparing outlines','calibration':'Measuring references',
                'pair_start':'Calculating kerning','geometry':'Checking distances',
                'fields':'Analyzing shapes','interaction':'Comparing spacing',
                'balance':'Checking visual balance','search_complete':'Checking result',
                'validation':'Checking result','pair_complete':'Calculating kerning',
                'finishing':'Preparing preview','complete':'Preparing preview'}
        label=labels.get(stage,'Calculating')
        if 'pair_index' in event:
            index=int(event['pair_index']);total=int(event['pair_total'])
            fraction=max(0.,min(1.,float(event.get('fraction',0))))
            work=int(event.get('pair_work_total',1))
            job['total_work']=total*work+1
            percent=100*(index+fraction)*work/job['total_work']
            self.set_status('Kerning · pair %d of %d'%(index+1,total))
        else:
            done,total=event.get('completed'),event.get('total')
            percent=100*float(done)/float(total) if done is not None and total else None
            if stage in ('finishing','complete') and job.get('total_work'):
                percent=100*(job['total_work']-1)/job['total_work']
            self.set_status(label+(' · %d of %d'%(int(done),int(total)) if done is not None and total else ''))
        if percent is not None:
            percent=max(0.,min(100.,percent))
            self.w.progress.set(percent)
            self.w.progressValue.set('%d%%'%percent)
        else:self.w.progressValue.set('…')
        names=event.get('names') or []
        elapsed=time.monotonic()-job['started']
        detail=label+(' · '+' / '.join(names) if names else '')
        self.w.detail.set(detail)
        self.w.elapsed.set('%ds elapsed'%elapsed)

    def calculate(self,sender):
        if not self.valid_target():
            self.set_status('Target no longer exists. Refresh the list.')
            return
        self.stop_job()
        self.reset_results('Preparing geometry…')
        job={'process':None,'steps':prepare_job(self.source,self.target,saved_strength(self.target),self.is_instance,self.w.proof.get()),
             'started':time.monotonic(),'last_progress':{'stage':'snapshot'}}
        self.job=job
        self.show_calculation(True)
        self.w.activity.show(True)
        self.w.activity.start()
        self.w.cancel.enable(True)
        self.w.calculate.enable(False)
        self.show_progress(job)
        # Yield to AppKit before the first native interpolation/copy call.
        AppHelper.callLater(.02,self.prepare_step,job)

    def prepare_step(self,job):
        if self.closed or self.job is not job:return
        if not self.valid_target():
            self.stop_job();self.reset_results('Target closed or removed. Refresh.');return
        deadline=time.monotonic()+.012
        latest=None
        try:
            while time.monotonic()<deadline:
                latest=next(job['steps'])
                if self.closed or self.job is not job:
                    job['steps'].close()
                    return
                if latest['stage']=='snapshot' or latest.get('yield_to_ui'):break
        except StopIteration as finished:
            if self.closed or self.job is not job:return
            data,font,master_id=finished.value
            job['steps']=None
            try:self.launch_worker(job,data,font,master_id)
            except Exception as exc:self.fail_job(job,exc)
            return
        except Exception as exc:
            self.fail_job(job,exc);return
        self.show_progress(job,latest)
        AppHelper.callLater(.001,self.prepare_step,job)

    def launch_worker(self,job,data,test_font,master_id):
        if self.closed or self.job is not job:return
        if not self.valid_target():
            self.stop_job();self.reset_results('Target closed or removed. Refresh.');return
        job['data']=data
        tmp=tempfile.TemporaryDirectory()
        job['tmp']=tmp
        inp=Path(tmp.name)/'input.json';out=Path(tmp.name)/'output.json'
        inp.write_text(json.dumps(data))
        env=os.environ.copy()
        for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):env[key]='1'
        env['PYTHONIOENCODING']='utf-8'
        err=open(Path(tmp.name)/'stderr.log','w+',encoding='utf-8')
        job.update(out=out,err=err,test_font=test_font,master_id=master_id,
                   deadline=time.monotonic()+getattr(self,'worker_timeout',300),mailbox=ProgressMailbox())
        job['process']=subprocess.Popen([str(PYTHON),'-m',getattr(self,'worker_module','experiments.glyphs_worker'),str(inp),str(out)],
                cwd=str(ROOT),env=env,stdout=subprocess.PIPE,stderr=err,text=True,encoding='utf-8',
                start_new_session=getattr(self,'worker_process_group',False))
        reader=threading.Thread(target=read_progress,args=(job['process'].stdout,job['mailbox']),daemon=True)
        reader.start()
        self.show_progress(job,{'stage':'calibration','completed':0,'total':2})
        AppHelper.callLater(.1,self.poll,job)

    def fail_job(self,job,exc):
        if self.closed or self.job is not job:return
        self.stop_job()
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
        event=job['mailbox'].take()
        self.show_progress(job,event)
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
            if job.get('rescale') and self.output is not None:self.output.restore()
            self.cached_data={k:v for k,v in job['data'].items() if k!='rescale_report'}
            self.cached_report=report
            self.output_master_id=job['master_id']
            self.output_text=report.get('proof_text')
            self.output_font=job['test_font']
            if not job.get('rescale'):self.test_tab=None
            try:
                self.output=TestOutput(job['test_font'],job['master_id'],report)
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
            for row in report.get('skipped',[]):
                lines.append(' / '.join(row['names'])+'    SKIPPED: '+row['reason'])
            lines.extend(['','Absolute values from unkerned advances.','JSON: '+str(out)])
            self.w.results.set('\n'.join(lines))
            self.w.progress.set(100)
            self.w.progressValue.set('100%')
            self.w.detail.set('Completed')
            self.w.elapsed.set('%ds elapsed'%(time.monotonic()-job['started']))
            self.set_status('%d pairs · %s'%(len(report['pairs']),str(self.target.name)))
        except Exception as exc:
            self.set_status('Calculation failed; see report.')
            self.w.results.set(str(exc))
        finally:self.stop_job()
        if self.output is not None:self.preview_model()

    def show_test_font(self):
        if self.output is None:raise ValueError('Calculate eligible pairs first')
        font=self.output_font
        if not any(f==font for f in Glyphs.fonts):
            font.familyName=str(self.source.familyName)+' OptiKern Test'
            font.show()
        if self.test_tab is None or not any(t==self.test_tab for t in font.tabs):
            text=getattr(self,'output_text',None) or '\n'.join('/'+left+'/'+right for left,right,_ in self.output.rows)
            self.test_tab=font.newTab(text)
        self.test_tab.masterIndex=next(i for i,m in enumerate(font.masters) if m.id==self.output.master_id)
        # Native kerning is an Edit view setting, not a font feature entry.
        self.test_tab.graphicView().setDoKerning_(True)
        self.test_tab.redraw()
        return font

    def preview_model(self,sender=None):
        try:
            self.output.apply()
            self.show_test_font()
            self.set_status('%d pairs applied · Strength %g%% · separate test font'%(
                len(self.output.rows),self.cached_report['strength']))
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
            steps=job.get('steps')
            if steps is not None:
                try:steps.close()
                except ValueError:
                    # A native Glyphs call can reenter AppKit while next() is
                    # active. The preparation callback closes it on returning.
                    pass
            proc=job.get('process')
            if proc is not None and proc.poll() is None:
                if getattr(self,'worker_process_group',False):
                    try:os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                else:proc.kill()
                proc.wait()
            if job.get('err') is not None:job['err'].close()
            if job.get('tmp') is not None:job['tmp'].cleanup()
        if not self.closed:
            self.w.activity.stop()
            self.w.activity.show(False)
            self.w.cancel.enable(False)
            self.w.calculate.enable(self.valid_target())

    def cancel(self,sender):
        self.stop_job()
        self.reset_results('Calculation cancelled.')

    def close(self,sender):
        self.stop_job()
        self.closed=True
        if getattr(builtins,CONTROLLER_KEY,None) is self:
            delattr(builtins,CONTROLLER_KEY)


def main():
    source=Glyphs.font
    if source is None:raise RuntimeError('Open a font first')
    old=getattr(builtins,CONTROLLER_KEY,None)
    if old is not None and not old.closed:
        if old.source==source and getattr(old,'interface_version',0)==7:
            old.w.getNSWindow().makeKeyAndOrderFront_(None)
            return
        old.w.close()
    controller=ResearchWindow(source)
    setattr(builtins,CONTROLLER_KEY,controller)


if __name__=='__main__':
    try:main()
    except Exception:
        Glyphs.showMacroWindow()
        import traceback
        traceback.print_exc()
