"""Exact partial progress, real PCM/scripted ASR, snapshot-bound scheduling."""
import tempfile, unittest, wave, threading
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock
from vnvoice.recovery_attempt_evidence import balanced_windows,validated_attempt_windows,reviewed_attempt_windows
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.subtitle_completion import CompletionRun
from vnvoice.auto_recovery_ledger import record_empty,restore_history
from vnvoice.mixed_review import MixedReview
from vnvoice.mixed_review_store import save_mixed,restore_mixed,storage_key
from vnvoice.completion_checkpoint import _read,_write
from vnvoice.video_tools import Cue
from vnvoice.review_workspace import ReviewRow
from vnvoice.recognition_quality_controller import final_quality
from vnvoice.completion_guidance import attach_guidance,current_guidance,review_ranges
from vnvoice.speech_workspace import build_speech_map
from vnvoice.media_integrity import source_signature
from test_rc1082_mixed_handoff import key,strict
from test_rc1077_recovery_controller import method

FIX=Path(__file__).resolve().parent/'media'/'rc52'/'narration.wav'
REGIONS=[(500,960),(4000,5000),(8500,9548)]
OPTS=dict(beam_size=3,patience=1)
class Model:
    def __init__(self,answer=()):self.calls=[];self.answer=answer
    def transcribe(self,x,**kw):
        self.calls.append(len(x));return iter(self.answer),S(language='en')
class Result(list):
    recovery_attempt_complete=False
    def __init__(self,proof,rows=()):super().__init__(rows);self.recovery_attempt_windows=proof

def run_fixture():
    model=Model()
    with wave.open(str(FIX),'rb') as f:
        packed=recognize_packed(model,f,REGIONS,'en',OPTS,retry=False,budget=DecodeBudget(2,10))
        deep=recover_residual(model,f,REGIONS,packed,'en',OPTS,mode='balanced',budget=DecodeBudget(1,3))
    proof=balanced_windows('balanced',REGIONS,REGIONS,packed.packed_report,deep.deep_report,deep)
    return model,packed,deep,proof

class RegionAttemptTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def test_fixture_partial_progress_and_exact_pcm_zero(self):
        m,p,d,proof=run_fixture()
        self.assertEqual(len(m.calls),2)
        self.assertEqual(p.packed_report['pcm_zero_windows'],[(4000,5000)])
        self.assertEqual(d.deep_report['context_deferred'],[(500,960)])
        self.assertEqual(proof,[(4000,5000),(8500,9548)])
        self.assertEqual(d.deep_report['deferred'],1)
        self.assertFalse(d)
    def test_resume_only_unattempted_geometry(self):
        _,_,d,proof=run_fixture()
        r=Result(proof,d);run=CompletionRun()
        run.plan(REGIONS,[],12000);run.record_result(r)
        self.assertEqual(run.confirmed_attempted,proof)
        self.assertEqual(run.incomplete_batches,1)
        self.assertTrue(record_empty(self.root,'a'*64,12000,REGIONS,r))
        history=restore_history(self.root,'a'*64,12000)
        self.assertEqual(history,proof)
        self.assertEqual(CompletionRun().plan(REGIONS,[],12000,prior_empty=history)[0],((500,960),))
        self.assertEqual(restore_history(self.root,'b'*64,12000),[])
    def test_rejected_proposal_blocks_whole_target(self):
        r=Result(REGIONS)
        self.assertEqual(reviewed_attempt_windows(r,REGIONS,[Cue(8500,9100,'declined')]),REGIONS[:2])
        self.assertEqual(reviewed_attempt_windows(r,REGIONS,[Cue(10000,11000,'foreign')]),[])
    def test_malformed_and_foreign_proof(self):
        for proof in ([(500,961)],[(500,960),(500,960)],[(True,960)],None):
            self.assertFalse(validated_attempt_windows(Result(proof),REGIONS))
    def test_valid_complete_legacy(self):
        self.assertEqual(validated_attempt_windows(S(recovery_attempt_complete=True),REGIONS),REGIONS)
        self.assertFalse(validated_attempt_windows(Result([]),REGIONS))
    def test_invalid_native_rows_no_partial_proof(self):
        invalid=S(start=0,end=99,text='bad',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)
        with wave.open(str(FIX),'rb') as f:
            packed=recognize_packed(Model([invalid]),f,REGIONS,'en',OPTS,retry=False,budget=DecodeBudget(2,10))
        self.assertFalse(packed.packed_report['primary_attempted'])
    def test_deferred_context_not_confirmed_by_overlap(self):
        m,p,d,_=run_fixture()
        report=dict(d.deep_report,context_attempted=REGIONS)
        self.assertNotIn((500,960),balanced_windows('balanced',REGIONS,REGIONS,p.packed_report,report,d))
        self.assertFalse(balanced_windows('deep',REGIONS,REGIONS,p.packed_report,report,d))
    def test_foreign_observation_fails_closed(self):
        m,p,d,_=run_fixture()
        report=dict(d.deep_report,context_attempted=[(0,12000)])
        self.assertFalse(balanced_windows('balanced',REGIONS,REGIONS,p.packed_report,report,d))
    def test_pcm_zero_conflict_fails_closed(self):
        m,p,d,_=run_fixture()
        self.assertFalse(balanced_windows('balanced',REGIONS,REGIONS,p.packed_report,d.deep_report,[Cue(4100,4200,'bad')]))
    def test_cancel_never_returns_evidence(self):
        event=threading.Event();event.set()
        with wave.open(str(FIX),'rb') as f:
            with self.assertRaises(InterruptedError):recognize_packed(Model(),f,REGIONS,'en',OPTS,retry=False,cancel=event)
    def test_mixed_partial_checkpoint_and_publish(self):
        k=key();spans=[(0,1000),(2000,3000),(4000,5000)]
        r=MixedReview(k);r.prepare_shared_recovery(spans,[],6000,[])
        r.finish_recovery_batch(k,0,[],[],partial=True,attempt_windows=spans[:2])
        self.assertEqual(r.confirmed_windows([]),spans[:2])
        self.assertTrue(save_mixed(self.root,r))
        restored=restore_mixed(self.root,k,[],6000)
        self.assertEqual(restored.confirmed_windows([]),spans[:2])
        sk=strict(k,spans=spans)
        self.assertTrue(restored.publish_confirmed(self.root,sk,6000,[]))
        self.assertEqual(restore_history(self.root,sk,6000),spans[:2])
        self.assertEqual(CompletionRun().plan(spans,[],6000,prior_empty=restore_history(self.root,sk,6000))[0],((4000,5000),))
    def test_mixed_corrupt_checkpoint_rejected(self):
        k=key();r=MixedReview(k);r.prepare_shared_recovery([(0,1000)],[],6000,[])
        r.finish_recovery_batch(k,0,[],[],partial=True,attempt_windows=[(0,1000)])
        self.assertTrue(save_mixed(self.root,r));sk=storage_key(self.root,k)
        payload=_read(self.root,'mixed_review',sk)
        payload['recovery_attempt_windows']=[[[0,1001]]]
        self.assertTrue(_write(self.root,'mixed_review',sk,payload))
        self.assertIsNone(restore_mixed(self.root,k,[],6000))
    def test_deep_retry_cannot_certify_balanced(self):
        k=key();r=MixedReview(k);r.prepare_shared_recovery([(0,1000)],[],6000,[])
        r.finish_recovery_batch(k,0,[],[],partial=True)
        self.assertTrue(r.prepare_retry())
        r.finish_recovery_batch(k,1,[],[],complete=True,attempt_windows=[(0,1000)])
        self.assertFalse(r.confirmed_windows([]))
    def test_residual_routes_exact_positions(self):
        coverage=dict(schema=1,mode='speech_first',sample_rate=16000,duration_seconds=12,
            speech_spans=[(0,64000)],recall_audit={'unresolved':[
              dict(start=.5,end=1.0,reason='vad_pcm_zero_conflict'),
              dict(start=1.,end=1.5,reason='inference_budget'),
              dict(start=1.5,end=2.,reason='ctc_occupied_review'),
              dict(start=2.,end=2.5,reason='partial_coverage')]})
        q=final_quality([],coverage)
        stamp=build_speech_map(coverage,FIX,source_signature(FIX))
        g=current_guidance(attach_guidance(stamp,[],q),[])
        rows=review_ranges({'recognition_guidance':g})
        self.assertTrue(any(a==500 and b==1000 and 'PCM/VAD' in label for a,b,label in rows))
        self.assertTrue(any(a==1000 and b==1500 and 'ngân sách' in label for a,b,label in rows))
        self.assertTrue(any(a==1500 and b==2000 and 'timecode' in label for a,b,label in rows))
        self.assertTrue(any(a==2000 and b==2500 and 'đổi phương pháp' in label for a,b,label in rows))
    def test_no_exclusions_full_scan_single_pass(self):
        sig=source_signature(FIX);ui=S(_video_recovery_context=lambda:(FIX,sig,'state',[]),
          _video_recovery_current=lambda *a:True,_recognition_content=lambda:'dialogue',
          _video_project_duration=lambda:12000,video_status=Mock(),video_asr_resume=Mock(),
          pro_timeline=Mock(),_timeline_refresh=Mock(),_video_autosave_session=Mock(),
          _video_offer_completion=Mock(),enqueue=Mock())
        run=method('_video_scan_missing_dialogue',PROJECT_DIR=self.root,QMessageBox=Mock(),QTimer=Mock())
        callback=Mock();run(ui,after_scan=callback)
        ui.enqueue.call_args.kwargs['success'](dict(schema=1,mode='gap_scan',sample_rate=16000,duration_seconds=12,
           speech_spans=[(8000,15000)],gap_samples=192000,scanned_samples=192000,avoided_pcm_samples=0,local_quiet_deferred=0))
        self.assertEqual(ui._speech_map_stamp['evidence_scope'],'full')
        self.assertIs(ui._subtitle_completion_pending,callback);ui._video_offer_completion.assert_not_called()
if __name__=='__main__':unittest.main()
