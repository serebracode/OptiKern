"""State/layout contracts without opening or operating the user's Glyphs app."""
import ast
from pathlib import Path
from tests.test_preparation import Control,Window
import unittest


def controller_class():
    path=Path(__file__).resolve().parents[1]/'glyphs_scripts/OptiKern_scope.py'
    node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='ScopeWindow')
    ns={'ResearchWindow':object}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
    return ns['ScopeWindow']


class ScopeUITests(unittest.TestCase):
    def test_text_mode_has_a_text_field_and_no_apply_then_whole_font_is_compact(self):
        cls=controller_class();c=cls.__new__(cls);c.multi_master=False
        names=('mode','proof','masterLabel','target','calculate','cancel','apply','strengthLabel','slider',
               'amount','percent','compare','status','progress','progressValue','activity','detail','elapsed')
        c.w=Window(**{n:Control() for n in names});c.w.mode.set(0)
        c.layout()
        self.assertTrue(c.w.proof.visible);self.assertFalse(c.w.apply.visible)
        self.assertEqual(c.w.getPosSize()[3],294)
        c.w.mode.set(1);c.layout()
        self.assertFalse(c.w.proof.visible);self.assertTrue(c.w.apply.visible)
        self.assertEqual(c.w.getPosSize()[3],218)

    def test_text_trial_cannot_apply_to_source_even_when_called_directly(self):
        cls=controller_class();c=cls.__new__(cls)
        c.w=Window(mode=Control());c.w.mode.set(0)
        c.cached_report={'proof_text':'AV','pairs':[]};c.job=None
        messages=[];c.set_status=messages.append
        c.apply_source()
        self.assertEqual(messages,['Test text is preview only. Use Whole font before Apply.'])
