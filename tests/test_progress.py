import io,json,subprocess,sys,tempfile
from pathlib import Path
import unittest
from optikern.progress import ProgressEmitter,ProgressMailbox,read_progress
from optikern.directional_field import Config,PairModel
from experiments.glyphs_worker import solve
from tests.test_glyphs_worker import item
from tests.test_directional_field import stems


class ProgressTests(unittest.TestCase):
    def test_notifications_preserve_solution_and_monotonic_classification_progress(self):
        a,b=stems();cfg=Config(movement_weight=2)
        ref=PairModel(a,b,(8,32),[0],cfg).measure(0)
        p=PairModel(a,b,(8,32),range(-10,16),cfg)
        expected=p.fit(ref);events=[]
        self.assertEqual(p.fit(ref,progress=events.append),expected)
        fractions=[e['fraction'] for e in events]
        self.assertEqual(fractions,sorted(fractions));self.assertEqual(fractions[-1],1)
        self.assertEqual(events[-1]['stage'],'search_complete')

    def test_worker_progress_is_optional_and_error_pairs_still_complete(self):
        data={'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},
              'pairs':[item(['A','V']),{**item(['bad','bad']),'reference':'missing'}]}
        expected=solve(data);events=[]
        self.assertEqual(solve(data,progress=events.append),expected)
        self.assertEqual(events[0]['stage'],'calibration')
        for index in range(2):
            pair=[e for e in events if e.get('pair_index')==index]
            self.assertEqual(pair[0]['stage'],'pair_start')
            self.assertEqual(pair[-1]['stage'],'pair_complete')
            self.assertEqual(pair[-1]['fraction'],1)
            self.assertEqual([e['fraction'] for e in pair],sorted(e['fraction'] for e in pair))
        self.assertEqual(events[-1]['stage'],'finishing')

    def test_throttling_keeps_completion_and_bounded_mailbox(self):
        out=io.StringIO();clock=[0.]
        emit=ProgressEmitter(out,clock=lambda:clock[0])
        emit({'stage':'geometry'});emit({'stage':'balance'})
        emit({'stage':'complete'})
        self.assertEqual([json.loads(s)['stage'] for s in out.getvalue().splitlines()],['geometry','complete'])
        box=ProgressMailbox()
        for n in range(1000):box.put({'stage':'geometry','completed':n})
        self.assertEqual(box.take()['completed'],999);self.assertIsNone(box.take())

    def test_real_subprocess_emits_progress_separately_from_result(self):
        data={'size':80,'upm':1000,'references':{'cap':item(['H','H'],8)},'pairs':[item(['Ж','quote'])]}
        with tempfile.TemporaryDirectory() as folder:
            inp,out=Path(folder)/'input.json',Path(folder)/'output.json'
            inp.write_text(json.dumps(data))
            result=subprocess.run([sys.executable,'-m','experiments.glyphs_worker',str(inp),str(out)],
                    cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,encoding='utf-8',timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            events=[json.loads(line) for line in result.stdout.splitlines()]
            self.assertEqual(events[-1]['stage'],'complete')
            self.assertEqual(json.loads(out.read_text()),json.loads(json.dumps(solve(data))))

    def test_reader_ignores_malformed_lines_and_closes_stream(self):
        stream=io.StringIO('not json\n[]\n{"stage":"complete"}\n');box=ProgressMailbox()
        read_progress(stream,box)
        self.assertEqual(box.take(),{'stage':'complete'});self.assertTrue(stream.closed)
