"""Three-entry automatic recovery integration; fake providers, exact intervals."""
import ast
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch

from vnvoice.auto_recovery_ledger import record_empty,restore_history,reset_history
from vnvoice.completion_pipeline import pipeline_key
from vnvoice.completion_checkpoint import _read,_write
from vnvoice.mixed_review import MixedReview
from vnvoice.mixed_review_store import save_mixed,restore_mixed,storage_key
from vnvoice.review_workspace import ReviewRow
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.subtitle_evidence_store import EPOCH
from vnvoice.video_tools import Cue

SPANS=[(0,1000),(2000,3000),(4000,5000)]
DURATION=6000
class Empty(list):recovery_attempt_complete=True

def key(state='state'):
    return ('source','identity',state,(('source','identity',('small','vi',5,True),'','dialogue','modelhash',123,EPOCH),'none'),'normal',DURATION,())

def strict(k,cues=(),spans=SPANS):
    return pipeline_key(k[3],cues,spans,DURATION,k[4],k[6])

def windows(review):
    return [(a,b) for batch in review.recovery_batches for a,b,_ in batch]

def view(c):return ReviewRow(c.start_ms,c.end_ms,'—',c.text)

def method(name,**env):
    tree=ast.parse((Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8'))
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
    node.decorator_list=[]
    g={'__package__':'vnvoice','__name__':'vnvoice.main',**env}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<mixed-controller>','exec'),g)
    return g[name]

class MixedHandoff(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.k=key();self.strict=strict(self.k)
    def review(self,history=()):
        r=MixedReview(self.k);r.prepare_shared_recovery(SPANS,[],DURATION,history);return r

    def test_all_paths_share_exact_targets(self):
        self.assertTrue(record_empty(self.root,self.strict,DURATION,SPANS[:1],Empty()))
        h=restore_history(self.root,self.strict,DURATION)
        r=self.review(h)
        self.assertEqual(windows(r),SPANS[1:])
        self.assertEqual(CompletionRun().plan(SPANS,[],DURATION,prior_empty=h)[0],tuple(SPANS[1:]))

    def test_prior_history_visible_in_review(self):
        r=self.review(SPANS[:1])
        self.assertIn('Đã thử ở phiên khác',r.recovery_detail())
        self.assertIn('vẫn cần nghe đối chiếu',r.recovery_detail())
        self.assertIn('1.00s',r.recovery_progress())

    def test_history_fragmentation_no_padding_reentry(self):
        r=self.review([(100,900)])
        self.assertEqual(windows(r),[(0,100),(900,1000),*SPANS[1:]])
        self.assertEqual(r.recovery_basis,((100,900),))

    def test_basis_clips_to_current_gaps(self):
        r=self.review([(0,1500),(5000,6000)])
        self.assertEqual(r.recovery_basis,((0,1000),))
        self.assertEqual(windows(r),SPANS[1:])

    def test_basis_frozen_while_history_grows(self):
        r=self.review(SPANS[:1]);original=r.recovery_batches
        r.prepare_shared_recovery(SPANS,[],DURATION,SPANS[:2])
        self.assertEqual(r.recovery_batches,original)
        self.assertTrue(save_mixed(self.root,r))
        restored=restore_mixed(self.root,self.k,[],DURATION)
        self.assertIsNotNone(restored)
        restored.prepare_shared_recovery(SPANS,[],DURATION,SPANS[:2])
        self.assertEqual(restored.recovery_batches,original)
        self.assertEqual(restored.recovery_basis,tuple(SPANS[:1]))

    def test_plan_rebuilt_once_per_loaded_session(self):
        from vnvoice.recovery_workspace import shared_recovery_schedule
        r=MixedReview(self.k)
        with patch('vnvoice.recovery_workspace.shared_recovery_schedule',wraps=shared_recovery_schedule) as build:
            r.prepare_shared_recovery(SPANS,[],DURATION,[])
            r.finish_recovery_batch(self.k,0,[],[],complete=True)
            r.prepare_retry()
            for _ in range(20):r.prepare_shared_recovery(SPANS,[],DURATION,[])
            self.assertEqual(build.call_count,1)
            self.assertTrue(save_mixed(self.root,r))
            restored=restore_mixed(self.root,self.k,[],DURATION)
            restored.prepare_shared_recovery(SPANS,[],DURATION,[])
            restored.prepare_shared_recovery(SPANS,[],DURATION,[])
            self.assertEqual(build.call_count,2)

    def test_reset_invalidates_old_frozen_history(self):
        r=self.review(SPANS[:1])
        self.assertTrue(save_mixed(self.root,r))
        self.assertTrue(reset_history(self.root,self.strict))
        restored=restore_mixed(self.root,self.k,[],DURATION)
        with self.assertRaises(ValueError): restored.prepare_shared_recovery(SPANS,[],DURATION,[])

    def test_apply_refuses_reset_history_before_mutation(self):
        r=self.review(SPANS[:1]);c=Cue(2000,2500,'new')
        r.finish_recovery_batch(self.k,0,[c],[view(c)],complete=True)
        ui=S(_queue_active=False,queue=[],_video_recovery_current=lambda *a:True,
             _video_mixed_key=lambda *a:self.k,_video_project_duration=lambda:DURATION,
             video_asr_resume=S(isChecked=lambda:True),video_cues=Mock())
        with patch('vnvoice.speech_workspace.validated_speech_spans',return_value=SPANS):
            with self.assertRaisesRegex(ValueError,'đặt lại'):
                method('_video_apply_mixed_review',PROJECT_DIR=self.root)(ui,r,[0],'source','identity','state',[])
        ui.video_cues.blockSignals.assert_not_called()

    def test_zero_schedule_still_bound_to_map(self):
        r=self.review(SPANS)
        self.assertEqual(r.recovery_batches,())
        self.assertTrue(save_mixed(self.root,r))
        restored=restore_mixed(self.root,self.k,[],DURATION)
        self.assertEqual(restored.recovery_basis,tuple(SPANS))
        with self.assertRaises(ValueError):restored.check_recovery_map([(0,2000)],DURATION)
        with self.assertRaises(ValueError):restored.check_recovery_map(None,DURATION)

    def test_completion_not_partial_coverage(self):
        r=self.review();c=Cue(2000,2500,'unapproved')
        r.finish_recovery_batch(self.k,0,[c],[view(c)],partial=True,complete=True)
        self.assertEqual(r.confirmed_windows([c]),[SPANS[0],SPANS[2]])
        self.assertTrue(r.prepare_retry())
        r.finish_recovery_batch(self.k,1,[],[],complete=True)
        self.assertEqual(r.recovery_completed,[True,False])
        self.assertEqual(r.confirmed_windows([c]),[SPANS[0],SPANS[2]])

    def test_deferred_and_foreign_not_published(self):
        r=self.review()
        r.finish_recovery_batch(self.k,0,[],[],partial=True,complete=False)
        self.assertEqual(r.confirmed_windows([]),[])
        r=self.review();c=Cue(5500,6000,'foreign')
        r.finish_recovery_batch(self.k,0,[c],[view(c)],complete=True)
        self.assertEqual(r.confirmed_windows([]),[])

    def test_publish_empty_collection_then_auto(self):
        r=self.review(SPANS[:1])
        self.assertTrue(record_empty(self.root,self.strict,DURATION,SPANS[:1],Empty()))
        r.finish_recovery_batch(self.k,0,[],[],complete=True)
        self.assertTrue(r.prepare_retry())
        r.finish_recovery_batch(self.k,1,[],[],complete=False)
        self.assertTrue(r.publish_confirmed(self.root,self.strict,DURATION,[]))
        h=restore_history(self.root,self.strict,DURATION)
        self.assertEqual(h,SPANS)
        self.assertFalse(CompletionRun().plan(SPANS,[],DURATION,prior_empty=h)[0])

    def test_approved_transaction_carries_only_resolved_regions(self):
        r=self.review(SPANS[:1]);c=Cue(2000,2500,'approved');d=Cue(4000,4500,'declined')
        r.finish_recovery_batch(self.k,0,[c,d],[view(c),view(d)],complete=True)
        new_key=strict(key('changed'),[c])
        self.assertTrue(r.publish_confirmed(self.root,new_key,DURATION,[d],carry_basis=True))
        self.assertEqual(restore_history(self.root,new_key,DURATION),SPANS[:2])
        self.assertEqual(CompletionRun().plan(SPANS,[c],DURATION,prior_empty=restore_history(self.root,new_key,DURATION))[0],(SPANS[2],))

    def test_legacy_collection_does_not_publish(self):
        r=MixedReview(self.k);r.prepare_recovery([[(0,1000,'isolated')]])
        r.finish_recovery_batch(self.k,0,[],[],complete=True)
        self.assertTrue(r.publish_confirmed(self.root,self.strict,DURATION,[]))
        self.assertEqual(restore_history(self.root,self.strict,DURATION),[])

    def test_persisted_flags_validated(self):
        r=self.review();r.finish_recovery_batch(self.k,0,[],[],complete=True)
        r.prepare_retry();r.finish_recovery_batch(self.k,1,[],[],complete=False)
        self.assertTrue(save_mixed(self.root,r))
        restored=restore_mixed(self.root,self.k,[],DURATION)
        self.assertEqual(restored.recovery_completed,[True,False])
        k=storage_key(self.root,self.k)
        data=_read(self.root,'mixed_review',k)
        data['recovery_completed']=[True,True]
        self.assertTrue(_write(self.root,'mixed_review',k,data))
        self.assertIsNone(restore_mixed(self.root,self.k,[],DURATION))

    def test_controller_dispatches_only_new_targets_and_checkpoints_before_worker(self):
        self.assertTrue(record_empty(self.root,self.strict,DURATION,SPANS[:1],Empty()))
        r=MixedReview(self.k);r.automatic=True
        ui=S(_mixed_subtitle_review=r,_video_recovery_context=lambda:('source','identity','state',[]),
             _video_mixed_key=lambda *a:self.k,_video_project_duration=lambda:DURATION,
             video_asr_resume=S(isChecked=lambda:True),video_status=Mock(),_video_run_missing_regions=Mock())
        box=Mock()
        with patch('vnvoice.speech_workspace.validated_speech_spans',return_value=SPANS):
            method('_video_collect_mixed_next',PROJECT_DIR=self.root,QMessageBox=box)(ui,r)
        box.warning.assert_not_called()
        self.assertEqual(ui._video_run_missing_regions.call_args.args[0],SPANS[1:])
        checkpoint=restore_mixed(self.root,self.k,[],DURATION)
        self.assertIsNotNone(checkpoint)
        self.assertEqual(checkpoint.recovery_cursor,0)
        self.assertEqual(checkpoint.recovery_basis,tuple(SPANS[:1]))

    def test_failed_checkpoint_stops_worker_dispatch(self):
        r=MixedReview(self.k);r.automatic=True
        ui=S(_mixed_subtitle_review=r,_video_recovery_context=lambda:('source','identity','state',[]),
             _video_mixed_key=lambda *a:self.k,_video_project_duration=lambda:DURATION,
             video_asr_resume=S(isChecked=lambda:True),video_status=Mock(),_video_run_missing_regions=Mock())
        box=Mock()
        with patch('vnvoice.speech_workspace.validated_speech_spans',return_value=SPANS),patch('vnvoice.mixed_review_store.save_mixed',return_value=False):
            method('_video_collect_mixed_next',PROJECT_DIR=self.root,QMessageBox=box)(ui,r)
        ui._video_run_missing_regions.assert_not_called();box.warning.assert_called_once()

    def test_actual_stage_records_completed_flag(self):
        r=self.review();r.automatic=True;r.recovery_active=0
        ui=S(_mixed_subtitle_review=r,_video_recovery_current=lambda *a:True,_video_mixed_key=lambda *a:self.k,
             video_asr_resume=S(isChecked=lambda:True),video_status=Mock(),_queue_active=True,_video_collect_mixed_next=Mock())
        self.assertTrue(method('_video_stage_mixed',PROJECT_DIR=self.root,QTimer=Mock())(ui,'addition',[],[],'source','identity','state',[],mixed_batch=(r,0),partial=True,complete=True))
        self.assertEqual(restore_mixed(self.root,self.k,[],DURATION).recovery_completed,[True])
        self.assertEqual(restore_history(self.root,self.strict,DURATION),[])
        ui._video_collect_mixed_next.assert_not_called()
        ui._subtitle_completion_pending();ui._video_collect_mixed_next.assert_called_once_with(r)

if __name__=='__main__':unittest.main()
