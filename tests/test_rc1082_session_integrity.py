"""RC1082 completion: deterministic cross-entry recovery and snapshot checks."""
import ast
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch

from vnvoice.auto_recovery_ledger import record_empty,record_confirmed,restore_history,reset_history
from vnvoice.completion_checkpoint import save_reviewed_batch,restore_run
from vnvoice.completion_pipeline import CompletionPipeline,pipeline_key,save_pipeline,restore_pipeline,reset_pipeline
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.video_tools import Cue
from vnvoice.recovery_stop import save_stop,covers_current_gaps
from test_rc1077_recovery_controller import method

KEY='a'*64
OTHER='b'*64
DONE=S(recovery_attempt_complete=True)
class Empty(list):
    recovery_attempt_complete=True

class SessionIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def test_cross_entry_reads_reviewed_and_empty(self):
        spans=[(0,1000),(2000,3000),(4000,5000)]
        run=CompletionRun(max_target_ms=1000)
        self.assertEqual(run.plan(spans,[],5000)[0],((0,1000),))
        run.record_result(DONE)
        self.assertTrue(save_reviewed_batch(self.root,KEY,run))
        self.assertTrue(record_empty(self.root,KEY,5000,[(2000,3000)],Empty()))
        history=restore_history(self.root,KEY,5000)
        self.assertEqual(history,spans[:2])
        self.assertEqual(CompletionRun().plan(spans,[],5000,prior_empty=history)[0],((4000,5000),))

    def test_controlled_edit_carries_prior_and_new_confirmed(self):
        spans=[(0,1000),(2000,3000),(4000,5000)]
        self.assertTrue(record_empty(self.root,KEY,5000,spans[:1],Empty()))
        run=CompletionRun(max_target_ms=1000)
        self.assertEqual(run.plan(spans,[],5000,prior_empty=restore_history(self.root,KEY,5000))[0],(spans[1],))
        run.record_result(DONE)
        self.assertTrue(record_confirmed(self.root,OTHER,5000,run))
        self.assertEqual(restore_history(self.root,OTHER,5000),spans[:2])
        self.assertEqual(CompletionRun().plan(spans,[Cue(2000,3000,'approved')],5000,prior_empty=restore_history(self.root,OTHER,5000))[0],(spans[2],))

    def test_unresolved_and_deferred_excluded(self):
        spans=[(0,1000),(2000,3000),(4000,5000)]
        run=CompletionRun(max_target_ms=2000)
        run.plan(spans,[],5000);run.record_result(DONE,unresolved=[Cue(0,1000,'declined')])
        run.plan(spans,[],5000);run.record_result([])
        self.assertTrue(record_confirmed(self.root,KEY,5000,run))
        self.assertEqual(restore_history(self.root,KEY,5000),[(2000,3000)])
        self.assertFalse(covers_current_gaps(restore_history(self.root,KEY,5000),spans))

    def test_reset_both_stores_same_snapshot_only(self):
        run=CompletionRun();run.plan([(0,1000)],[],1000);run.record_result(DONE)
        for k in (KEY,OTHER):
            self.assertTrue(save_reviewed_batch(self.root,k,run))
            self.assertTrue(record_empty(self.root,k,1000,[(0,1000)],Empty()))
            self.assertTrue(save_pipeline(self.root,k,CompletionPipeline(['recover'])))
            self.assertTrue(save_stop(self.root,k,DONE,'empty'))
        self.assertEqual(reset_pipeline(self.root,KEY).completed,[])
        self.assertEqual(restore_history(self.root,KEY,1000),[])
        self.assertIsNone(restore_run(self.root,KEY,1000))
        self.assertEqual(restore_history(self.root,OTHER,1000),[(0,1000)])
        self.assertEqual(restore_pipeline(self.root,OTHER).completed,['recover'])

    def test_reset_failure_prevents_success(self):
        with patch('vnvoice.completion_checkpoint.clear_reviewed_batch',return_value=False):
            self.assertFalse(reset_history(self.root,KEY))
            with self.assertRaises(OSError): reset_pipeline(self.root,KEY)

    def test_strict_snapshot_key(self):
        scope=(('source','identity',('small',),'','dialogue','model',123,'epoch'),'none')
        cues=[Cue(0,1000,'speech')]
        key=pipeline_key(scope,cues,[(0,2000)],2000,'normal',set())
        self.assertTrue(record_empty(self.root,key,2000,[(1000,2000)],Empty()))
        for changed in (pipeline_key(scope,cues,[(0,2000)],2000,'high',set()),
                        pipeline_key(scope,cues,[(0,2000)],2000,'normal',{0}),
                        pipeline_key(scope,cues,[(0,1900)],2000,'normal',set())):
            self.assertEqual(restore_history(self.root,changed,2000),[])
        fn=method('_video_completion_checkpoint_key')
        ui=S(_video_pipeline_context=lambda *a:('spans','scope',key))
        self.assertEqual(fn(ui,'source','identity',cues),key)

    def test_pipeline_does_not_persist_changed_recovery_as_complete(self):
        run=CompletionPipeline(['recover','timing'])
        run.finish_recovery('snapshot_changed',[(0,1000)],[])
        self.assertTrue(run.recovery_pending)
        self.assertTrue(save_pipeline(self.root,KEY,run))
        self.assertEqual(restore_pipeline(self.root,KEY).completed,['timing'])

    def test_mixed_completed_schedule_validated(self):
        from vnvoice.mixed_review import MixedReview
        review=MixedReview('key')
        review.prepare_recovery([[(0,1000,'isolated')]])
        review.finish_recovery_batch('key',0,[],[])
        review.prepare_retry()
        review.finish_recovery_batch('key',1,[],[])
        with self.assertRaises(ValueError):review.prepare_recovery([[(0,2000,'isolated')]])
        review.prepare_recovery([[(0,1000,'isolated')]])

    def test_worker_map_change_drops_result(self):
        from vnvoice.media_integrity import source_signature
        from vnvoice.speech_workspace import build_speech_map
        source=self.root/'video.mp4';source.write_bytes(b'video')
        sig=source_signature(source)
        def stamp(end):
            return build_speech_map(dict(schema=1,sample_rate=16000,mode='gap_scan',duration_seconds=2,speech_spans=[(0,end)]),source,sig)
        ui=S(video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'vi'),
             video_asr_beam=S(value=lambda:5),video_asr_resume=S(isChecked=lambda:True),
             video_asr_gap_verifier=S(currentData=lambda:'none'),_recognition_content=lambda:'dialogue',
             _video_project_duration=lambda:2000,_speech_map_stamp=stamp(16000),enqueue=Mock(),
             _video_review_missing_regions=Mock(),video_status=Mock())
        fn=method('_video_run_missing_regions',PROJECT_DIR=self.root)
        fn(ui,[(0,1000)],str(source),sig,'s',[],packed=True,recovery_mode='balanced')
        cb=ui.enqueue.call_args.kwargs['success']
        ui._speech_map_stamp=stamp(32000)
        cb([])
        ui._video_review_missing_regions.assert_not_called()
        self.assertIn('đã đổi',ui.video_status.setText.call_args.args[0])

    def test_legacy_stop_alone_does_not_skip_uncovered_windows(self):
        # Real controller guard: no old global stop token qualifies as interval evidence.
        code=Path(__file__).resolve().parents[1]/'src/vnvoice/video_recovery_controller.py'
        t=ast.parse(code.read_text())
        fn=next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name=='_video_pipeline_step')
        self.assertNotIn('restore_stop',ast.unparse(fn))
        self.assertIn('covers_current_gaps(history',ast.unparse(fn))

if __name__=='__main__':unittest.main()
