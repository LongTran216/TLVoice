"""Test shared transport and actual controller methods without faking Qt runtime."""
import ast
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock
from urllib.error import URLError
from vnvoice.story_workspace_state import StoryRequestGate,StaleStoryResult,validate_partition,review_counts
from vnvoice.story_inference_session import StoryInferenceSession
from vnvoice.story_scene_ai import ContextTooLarge,BudgetReached,check
from vnvoice.task_outcome import ServiceDeferred,ModelIntegrityError
from vnvoice.character_director import Segment

SRC=Path(__file__).resolve().parents[1]/'src/vnvoice'

def controller_class():
    # Execute the real class body, injecting only dependencies used by the
    # tested methods. No PySide6 import, no claims of actual Qt smoke.
    tree=ast.parse((SRC/'story_workspace_controller.py').read_text(encoding='utf-8'))
    node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='StoryWorkspaceMixin')
    ns=dict(validate_partition=validate_partition,review_counts=review_counts,
            QMessageBox=NS(information=Mock(),warning=Mock()))
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(SRC/'story_workspace_controller.py'),'exec'),ns)
    return ns['StoryWorkspaceMixin']

def row(text='“Đi.”',start=0,speaker='Chưa xác định',review='pending'):
    return Segment(start,start+len(text),text,'dialogue',speaker,'unknown',review)

def create_session(**kw):
    stats=dict(calls=0,cached_calls=0,service_request_failures=0)
    opts=dict(stats=stats,source_hash='source',endpoint='x',model='x',limit=4,cancel=None,
              request=lambda *a,**k:{'results':[]},probe=False,service_status=Mock(),
              check=check,context_error=ContextTooLarge,budget_error=BudgetReached)
    opts.update(kw);return StoryInferenceSession(**opts),stats

class Workspace(unittest.TestCase):
    def test_ticket_revision(self):
        g=StoryRequestGate();t=g.begin(('p','1'));g.require(t,('p','1'))
        g.invalidate()
        with self.assertRaises(StaleStoryResult):g.require(t,('p','1'))
        self.assertTrue(g.release(t));u=g.begin(('p','2'))
        self.assertFalse(g.release(t));self.assertIs(g.active,u)
    def test_wrong_context_and_double_begin(self):
        g=StoryRequestGate();t=g.begin(('p','1'))
        with self.assertRaises(RuntimeError):g.begin(('p','2'))
        with self.assertRaises(StaleStoryResult):g.require(t,('p','2'))
    def test_partition(self):
        r=row();validate_partition(r.text,[r]);validate_partition('',[])
        with self.assertRaises(ValueError):validate_partition(r.text+'x',[r])
        with self.assertRaises(ValueError):validate_partition(r.text,[row(start=1)])
        with self.assertRaises(ValueError):validate_partition('“Sai.”',[r])
    def test_counts_are_disjoint(self):
        r=[row(),row(speaker='Người A'),row(speaker='Chưa xác định',review='confirmed'),row(speaker='Người B',review='confirmed')]
        self.assertEqual(review_counts(r),dict(unknown=1,provisional=0,suggested=1,pending=2))
    def fake(self):
        v=controller_class()()
        v._director_gate=StoryRequestGate();v._queue_active=False;v.queue=[]
        v._director_panel=NS(setEnabled=Mock());v.director_status=NS(setText=Mock())
        v.cancel_event=Event();v._director_context=lambda:('p','1');v.enqueue=Mock()
        v.director_text=NS(toPlainText=lambda:'“Đi.”',setPlainText=Mock())
        v.director_page=NS(blockSignals=Mock(return_value=False),setValue=Mock())
        v._director_refresh=Mock()
        return v
    def test_callback_stale_rejected(self):
        v=self.fake();success=Mock();v._director_submit(Mock(),status='running',success=success)
        cb=v.enqueue.call_args.kwargs['success'];v._director_gate.invalidate()
        with self.assertRaises(StaleStoryResult):cb('old')
        success.assert_not_called();v._director_panel.setEnabled.assert_called_with(True);self.assertIsNone(v._director_gate.active)
    def test_callback_success_and_failure(self):
        v=self.fake();success=Mock();v._director_submit(Mock(),status='running',success=success)
        v.enqueue.call_args.kwargs['success']('good')
        success.assert_called_once_with('good');self.assertIsNone(v._director_gate.active)
        v._director_submit(Mock(),status='running',success=success)
        v.enqueue.call_args.kwargs['on_error']('cancel')
        self.assertIsNone(v._director_gate.active);v._director_panel.setEnabled.assert_called_with(True)
    def test_late_previous_failure_does_not_unlock_new(self):
        v=self.fake();v._director_submit(Mock(),status='running',success=Mock())
        old=v.enqueue.call_args.kwargs['on_error'];old('done')
        v._director_submit(Mock(),status='running',success=Mock());active=v._director_gate.active
        old('late');self.assertIs(v._director_gate.active,active);v._director_panel.setEnabled.assert_called_with(False)
    def test_enqueue_exception_unlocks(self):
        v=self.fake();v.enqueue.side_effect=RuntimeError('queue error')
        v._director_submit(Mock(),status='running',success=Mock())
        self.assertIsNone(v._director_gate.active);v._director_panel.setEnabled.assert_called_with(True)
    def test_publish_atomic_reject_bad_source(self):
        v=self.fake();previous=[row('“Cũ.”')];v._director_segments=previous
        with self.assertRaises(ValueError):v._director_publish('“Đi.”',('p','1'),previous)
        self.assertIs(v._director_segments,previous);v._director_refresh.assert_not_called()
        v._director_publish('“Đi.”',('p','1'),[row()]);self.assertEqual(v._director_source,'“Đi.”')
        self.assertFalse(v._director_dirty);v._director_refresh.assert_called_once()
    def test_restore_validates_before_edit(self):
        v=self.fake()
        with self.assertRaises(ValueError):v._director_publish('bad',('p','1'),[row()],replace_text=True)
        v.director_text.setPlainText.assert_not_called()
    def test_static_routes(self):
        main=ast.parse((SRC/'main.py').read_text(encoding='utf-8'))
        c=next(n for n in main.body if isinstance(n,ast.ClassDef) and n.name=='MainWindow')
        self.assertIn('StoryWorkspaceMixin',[ast.unparse(b) for b in c.bases])
        mix=controller_class()
        routed={n.attr for n in ast.walk(c) if isinstance(n,ast.Attribute) and n.attr.startswith('_director_')}
        main_methods={n.name for n in c.body if isinstance(n,ast.FunctionDef)}
        self.assertTrue(all(hasattr(mix,n) or n in main_methods or n in {'_director_gate','_director_segments','_director_source','_director_context_key','_director_dirty','_director_page_size','_director_review_indices','_director_visible_rows','_director_voice_signature','_director_voice_project','_director_quote_aliases','_director_quote_names','_director_edit_triggers','_director_panel','_director_verified_models'} for n in routed))
    def test_old_ui_contracts(self):
        import test_rc1072_story_layout as l,test_rc1072_story_scroll as s,test_rc1072_story_smart as m,test_rc1072_story_width as w
        for module in (l,s,m,w):
            for name in sorted(vars(module)):
                if name.startswith('test_'):getattr(module,name)()

class SharedSession(unittest.TestCase):
    def test_budget_and_cache(self):
        with TemporaryDirectory() as t:
            path=Path(t)/'checkpoint.db';request=Mock(return_value={'results':[]})
            a,st=create_session(checkpoint=path,cache_identity='verified',request=request,limit=1)
            self.assertEqual(a.reply({'targets':[1]},False),{'results':[]})
            with self.assertRaises(BudgetReached):a.reply({'targets':[1]},True)
            b,st=create_session(checkpoint=path,cache_identity='verified',request=request,limit=0,probe=True)
            b.reply({'targets':[1]},False);self.assertEqual(st['cached_calls'],1)
            b.service_status.assert_not_called();self.assertEqual(request.call_count,1)
    def test_checkpoint_write_error_disables_cache(self):
        a,st=create_session(checkpoint='x',cache_identity='verified',cache_factory=lambda _:NS(get=lambda k:None,put=Mock(side_effect=OSError('disk full'))))
        a.reply({'targets':[1]},False);self.assertTrue(st['checkpoint_error']);self.assertIsNone(a.cache)
    def test_context_rejected_does_not_consume_budget(self):
        a,st=create_session(request=Mock(side_effect=ContextTooLarge(5000,4096)))
        with self.assertRaises(ContextTooLarge):a.reply({},False)
        self.assertEqual(st['calls'],0)
    def test_service_latch(self):
        req=Mock(side_effect=URLError('offline'));a,st=create_session(request=req)
        for i in range(2):
            with self.assertRaises(ServiceDeferred):a.reply({'targets':[i]},False)
        self.assertEqual(req.call_count,1);self.assertEqual(st['service_request_failures'],1)
    def test_permanent_identity_error(self):
        a,st=create_session(request=Mock(side_effect=ModelIntegrityError('different model')))
        with self.assertRaises(ModelIntegrityError):a.reply({},False)
        self.assertIsNone(a.service_error)
    def test_prepare_not_run_without_targets(self):
        prep=Mock();a,_=create_session(checkpoint='x',prepare_cache=prep,has_work=False)
        prep.assert_not_called()
    def test_invalid_reply_not_cached(self):
        cache=NS(get=lambda k:None,put=Mock())
        a,_=create_session(checkpoint='x',cache_identity='verified',cache_factory=lambda _:cache,request=lambda *a,**k:{'bad':True})
        with self.assertRaises(ValueError):a.reply({},False)
        cache.put.assert_not_called()

if __name__=='__main__':unittest.main()
