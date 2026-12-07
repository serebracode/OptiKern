"""Exercise real UI methods with lightweight Glyphs/AppKit stand-ins."""
import ast,copy,inspect,math,sys,time
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from optikern.font_policy import fixed_pitch_reason
from optikern.proofing import proof_pairs


class Collection(list):
    def __getitem__(self,key):
        if isinstance(key,str):return next((x for x in self if key in (getattr(x,'name',None),getattr(x,'id',None))),None)
        return super().__getitem__(key)


class Shape:
    def isEmpty(self):return False
    def bounds(self):return NS(origin=NS(x=30,y=0),size=NS(width=420,height=700))
    def containsPoint_(self,p):return 30<=p[0]<=450 and 0<=p[1]<=700


class Font:
    def __init__(self):
        self.copies=0;self.upm=1000;self.familyName='Fixture';self.customParameters={'isFixedPitch':False}
        self.masters=Collection([NS(id='master',name='Regular',axes=[400],userData={})])
        self.selectedFontMaster=self.masters[0];self.instances=[];self.glyphs=Collection()
        for name,width in [('H',600),('n',500),('A',650),('V',650)]:
            glyph=NS(name=name,unicode='%04X'%ord(name),export=True)
            layer=NS(parent=glyph,width=width,completeBezierPath=Shape())
            glyph.layers={'master':layer};self.glyphs.append(glyph)
        self.selectedLayers=[self.glyphs['A'].layers['master'],self.glyphs['V'].layers['master']]
    def copy(self):
        self.copies+=1
        return copy.deepcopy(self)


class Control:
    def __init__(self):self.value=None;self.enabled=True;self.running=False;self.visible=True
    def set(self,v):self.value=v
    def get(self):return self.value
    def enable(self,v):self.enabled=v
    def start(self):self.running=True
    def stop(self):self.running=False
    def show(self,v):self.visible=v
    def setPosSize(self,v):self.position=v


class Window(NS):
    def getPosSize(self):return getattr(self,'position',(0,0,510,450))
    def setPosSize(self,v):self.position=v
    def getNSWindow(self):return self
    def setContentMinSize_(self,v):self.minimum=v


def load_definitions(source):
    path=Path(__file__).resolve().parents[1]/'glyphs_scripts/OptiKern_preview.py'
    tree=ast.parse(path.read_text())
    functions=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
    scheduled=[]
    namespace=dict(PYTHON=Path(sys.executable),SIZE=80,DEFAULT_STRENGTH=35,MOVEMENT_WEIGHT=2,
                   PROFILE_KEY='strength',CAP_REFERENCE=('H','H'),LOWER_REFERENCE=('n','n'),
                   CUSTOM_PAIRS=[],DEFAULT=['AV'],proof_pairs=proof_pairs,fixed_pitch_reason=fixed_pitch_reason,NSPoint=lambda x,y:(x,y),
                   math=math,time=time,Glyphs=NS(fonts=[source]),
                   AppHelper=NS(callLater=lambda delay,fn,*args:scheduled.append((fn,args))))
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),namespace)
    return namespace,scheduled


class PreparationTests(unittest.TestCase):
    def test_text_trial_filters_ineligible_pairs_before_rasterization(self):
        source=Font();namespace,_=load_definitions(source)
        steps=namespace['prepare_job'](source,source.masters[0],35,False,'AV VA',allowed_names=lambda f,m:['A'])
        with self.assertRaisesRegex(RuntimeError,'No usable pair outlines'):list(steps)

    def test_proof_text_overrides_selection_and_deduplicates_pairs(self):
        source=Font();namespace,_=load_definitions(source)
        text='AVAVA AV'
        steps=namespace['prepare_job'](source,source.masters[0],35,False,text)
        while True:
            try:next(steps)
            except StopIteration as done:data,_,_=done.value;break
        self.assertEqual([p['names'] for p in data['pairs']],[['A','V'],['V','A']])
        self.assertEqual(data['proof_text'],text)

    def test_missing_pairs_are_retained_as_reportable_diagnostics(self):
        source=Font();namespace,_=load_definitions(source)
        namespace['CUSTOM_PAIRS']=[('A','V'),('missing','V')]
        steps=namespace['prepare_job'](source,source.masters[0],35,False)
        while True:
            try:next(steps)
            except StopIteration as done:data,_,_=done.value;break
        self.assertEqual(len(data['pairs']),1)
        self.assertEqual(data['skipped'],[{'names':['missing','V'],'reason':'Glyph missing from this font'}])

    def test_preview_enables_native_kerning_without_a_kern_feature(self):
        source=Font();namespace,_=load_definitions(source)
        controller=namespace['ResearchWindow'].__new__(namespace['ResearchWindow'])
        enabled=[];redrawn=[]
        view=NS(setDoKerning_=enabled.append)
        tab=NS(graphicView=lambda:view,redraw=lambda:redrawn.append(True))
        source.tabs=[tab]
        controller.output=NS(master_id='master')
        controller.output_font=source;controller.test_tab=tab
        self.assertIs(controller.show_test_font(),source)
        self.assertEqual(enabled,[True]);self.assertEqual(tab.masterIndex,0)
        self.assertEqual(redrawn,[True])

    def test_yields_during_rasterization_and_uses_frozen_geometry(self):
        source=Font();namespace,_=load_definitions(source)
        steps=namespace['prepare_job'](source,source.masters[0],35,False)
        self.assertEqual(next(steps)['stage'],'snapshot');self.assertEqual(source.copies,0)
        self.assertEqual(next(steps)['stage'],'inventory');self.assertEqual(source.copies,1)
        source.glyphs['A'].layers['master'].width=2000
        events=[]
        while True:
            try:events.append(next(steps))
            except StopIteration as done:data,font,master_id=done.value;break
        self.assertGreater(len(events),10)
        self.assertIsNot(font,source);self.assertEqual(font.glyphs['A'].layers['master'].width,650)
        self.assertEqual(master_id,'master');self.assertEqual(data['pairs'][0]['names'],['A','V'])
        self.assertEqual(events[-1]['completed'],events[-1]['total'])

    def test_fixed_pitch_refusal_says_whether_it_was_declared_or_inferred(self):
        source=Font();namespace,_=load_definitions(source)
        for glyph in source.glyphs:glyph.layers['master'].width=600
        with self.assertRaisesRegex(ValueError,'inferred from 4 equal advances'):
            list(namespace['prepare_job'](source,source.masters[0],35,False))
        source.customParameters['isFixedPitch']=True
        with self.assertRaisesRegex(ValueError,'declared by the font'):
            list(namespace['prepare_job'](source,source.masters[0],35,False))

    def test_cancel_before_scheduled_preparation_prevents_snapshot_and_stale_updates(self):
        source=Font();namespace,scheduled=load_definitions(source)
        controller=namespace['ResearchWindow'].__new__(namespace['ResearchWindow'])
        controller.source=source;controller.target=source.masters[0];controller.is_instance=False
        controller.job=None;controller.closed=False
        controller.w=Window(**{n:Control() for n in ['model','original','results','status','progress','progressValue','detail','elapsed','activity','cancel','calculate','proof']})
        controller.reset_results()
        self.assertFalse(controller.w.progress.visible)
        self.assertFalse(controller.w.results.visible)
        self.assertFalse(controller.w.activity.visible)
        self.assertEqual(controller.w.getPosSize()[3],398)
        controller.calculate(None);old=controller.job
        self.assertTrue(controller.w.activity.running)
        self.assertTrue(controller.w.activity.visible)
        self.assertTrue(controller.w.progress.visible)
        self.assertTrue(controller.w.results.visible)
        self.assertEqual(controller.w.getPosSize()[3],620)
        controller.cancel(None)
        self.assertEqual(inspect.getgeneratorstate(old['steps']),'GEN_CLOSED')
        for fn,args in scheduled:fn(*args)
        controller.poll(old);controller.show_progress(old,{'stage':'complete'})
        self.assertIsNone(controller.job);self.assertEqual(source.copies,0)
        self.assertFalse(controller.w.activity.running)
        self.assertFalse(controller.w.activity.visible)
        self.assertFalse(controller.w.results.visible)
        self.assertEqual(controller.w.status.value,'Calculation cancelled.')

    def test_reentrant_cancel_during_native_step_cannot_launch_worker(self):
        source=Font();namespace,_=load_definitions(source)
        controller=namespace['ResearchWindow'].__new__(namespace['ResearchWindow'])
        controller.source=source;controller.target=source.masters[0];controller.is_instance=False
        controller.closed=False
        controller.w=Window(**{n:Control() for n in ['model','original','results','status','progress','progressValue','detail','elapsed','activity','cancel','calculate']})
        def native_step():
            controller.cancel(None)
            yield {'stage':'prepare','completed':1,'total':2}
        steps=native_step();job={'steps':steps,'process':None,'started':time.monotonic()}
        controller.job=job
        controller.launch_worker=lambda *args:self.fail('Cancelled preparation launched a worker')
        controller.prepare_step(job)
        self.assertIsNone(controller.job)
        self.assertEqual(inspect.getgeneratorstate(steps),'GEN_CLOSED')

    def test_numerical_bar_waits_for_report_processing_before_100_percent(self):
        source=Font();namespace,_=load_definitions(source)
        controller=namespace['ResearchWindow'].__new__(namespace['ResearchWindow'])
        controller.closed=False
        controller.w=NS(**{n:Control() for n in ['status','progress','progressValue','detail','elapsed']})
        job={'started':time.monotonic()};controller.job=job
        percentages=[]
        for index,fraction in [(0,0),(0,.5),(0,1),(1,0),(1,1)]:
            controller.show_progress(job,{'stage':'interaction','pair_index':index,'pair_total':2,
                                          'pair_work_total':66,'fraction':fraction})
            percentages.append(controller.w.progress.value)
        controller.show_progress(job,{'stage':'complete','completed':2,'total':2})
        self.assertEqual(percentages,sorted(percentages))
        self.assertLess(controller.w.progress.value,100)
        self.assertTrue(controller.w.elapsed.value.endswith('elapsed'))
