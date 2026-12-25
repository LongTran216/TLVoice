"""Real PCM fixture, controlled decoder and fail-closed handoff tests."""
import tempfile, unittest, wave, threading, shutil
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
from test_rc1084_region_attempts import FIX, REGIONS, OPTS, Model, run_fixture
from vnvoice.context_resume import update,resume_targets,deferred_after_empty,KIND
from vnvoice.completion_checkpoint import _write
from vnvoice.auto_recovery_ledger import reset_history
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget,RecoveryLedger
from vnvoice.recovery_attempt_evidence import balanced_windows
from vnvoice.recovery_candidate_gate import signal_cues
from vnvoice.video_tools import Cue

KEY='a'*64; PCM='b'*64; TARGET=[(500,960)]
def row(a,b,text):
    return S(start=a,end=b,text=text,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
class DecisionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        _,self.p,self.d,_=run_fixture()
    def save(self):
        return update(self.root,KEY,PCM,REGIONS,self.p.packed_report,self.d.deep_report,self.d)
    def test_exact_stage_resume(self):
        self.assertTrue(self.save())
        self.assertEqual(resume_targets(self.root,KEY,PCM,REGIONS),TARGET)
        m=Model()
        with wave.open(str(FIX)) as f:
            p=recognize_packed(m,f,TARGET,'en',OPTS,retry=False,budget=DecodeBudget(2,10),resume_primary=TARGET)
            d=recover_residual(m,f,TARGET,p,'en',OPTS,mode='balanced',budget=DecodeBudget(1,3),priority_targets=TARGET)
        self.assertEqual(p.packed_report['context_resume_windows'],TARGET)
        self.assertEqual(m.calls,[24960])
        self.assertEqual(balanced_windows('balanced',TARGET,TARGET,p.packed_report,d.deep_report,d),TARGET)
        self.assertTrue(update(self.root,KEY,PCM,TARGET,p.packed_report,d.deep_report,d))
        self.assertFalse(resume_targets(self.root,KEY,PCM,TARGET))
    def test_identity(self):
        self.save()
        for key, pcm, target in [('c'*64,PCM,TARGET),(KEY,'c'*64,TARGET),(KEY,PCM,[(500,959)]),(KEY,PCM,[(499,960)])]:
            self.assertEqual(resume_targets(self.root,key,pcm,target),[])
    def test_reset(self):
        self.save();reset_history(self.root,KEY)
        self.assertFalse(resume_targets(self.root,KEY,PCM,TARGET))
    def test_corruption_and_duplicates(self):
        self.save()
        for data in [dict(schema=1,pcm_key=PCM,windows=TARGET*2),dict(schema=True,pcm_key=PCM,windows=TARGET),dict(schema=1,pcm_key=PCM,windows=[(True,960)])]:
            _write(self.root,KIND,KEY,data)
            self.assertFalse(resume_targets(self.root,KEY,PCM,TARGET))
    def test_incomplete_and_foreign_evidence(self):
        for changes in [dict(context_deferred=[(500,959)]),dict(context_attempted=[(500,501)]),dict(context_deferred=[(0,960)]),dict(decode_errors=1)]:
            self.assertFalse(deferred_after_empty(REGIONS,self.p.packed_report,dict(self.d.deep_report,**changes),[]))
    def test_nonempty_pack_no_receipt(self):
        self.assertFalse(deferred_after_empty(REGIONS,dict(self.p.packed_report,primary_empty_windows=[]),self.d.deep_report,[]))
        self.assertFalse(deferred_after_empty(REGIONS,self.p.packed_report,self.d.deep_report,[Cue(600,700,'accepted')]))
    def test_candidate_conflict_no_receipt_or_completion(self):
        for value in [1,'1',True]:
            p=dict(self.p.packed_report,pcm_zero_candidates_rejected=value,pcm_zero_candidate_windows=[(500,600)])
            self.assertFalse(deferred_after_empty(REGIONS,p,self.d.deep_report,[]))
            if type(value) is not int:self.assertFalse(balanced_windows('balanced',REGIONS,REGIONS,p,self.d.deep_report,[]))
        p=dict(self.p.packed_report,pcm_zero_candidates_rejected=1,pcm_zero_candidate_windows=[(4000,4100)])
        self.assertNotIn((4000,5000),balanced_windows('balanced',REGIONS,REGIONS,p,self.d.deep_report,[]))
    def test_exact_zero_and_voice(self):
        report={}
        with wave.open(str(FIX)) as f:
            self.assertEqual(signal_cues(f,[Cue(100,200,'bad'),Cue(550,800,'ok')],report=report),[Cue(550,800,'ok')])
        self.assertEqual(report['pcm_zero_candidate_windows'],[(100,200)])
    def test_packed_guard(self):
        m=Model([row(.1,.2,'bad'),row(.55,.8,'ok')])
        with wave.open(str(FIX)) as f:p=recognize_packed(m,f,[(0,1500)],'en',OPTS,retry=False)
        self.assertEqual(list(p),[Cue(550,800,'ok')])
        self.assertEqual(p.packed_report['pcm_zero_candidates_rejected'],1)
        self.assertFalse(p.packed_report['primary_empty_windows'])
    def test_context_guard(self):
        m=Model([row(.1,.2,'bad'),row(.55,.8,'ok')])
        with wave.open(str(FIX)) as f:d=recover_residual(m,f,[(0,1500)],[],'en',OPTS,mode='balanced',budget=DecodeBudget(1,3))
        self.assertEqual(list(d),[Cue(550,800,'ok')])
        self.assertGreaterEqual(d.deep_report['pcm_zero_candidates_rejected'],1)
    def test_manual_and_auto_language_do_not_skip(self):
        for lang,retry in [('auto',False),('en',True)]:
            m=Model()
            with wave.open(str(FIX)) as f:p=recognize_packed(m,f,TARGET,lang,OPTS,retry=retry,budget=DecodeBudget(1,10),resume_primary=TARGET)
            self.assertFalse(p.packed_report['context_resume_windows']);self.assertTrue(m.calls)
    def test_foreign_targets_no_skip(self):
        m=Model()
        with wave.open(str(FIX)) as f:p=recognize_packed(m,f,TARGET,'en',OPTS,retry=False,resume_primary=[(500,960),(1000,1200)])
        self.assertFalse(p.packed_report['context_resume_windows']);self.assertTrue(m.calls)
    def test_cancel(self):
        event=threading.Event();event.set()
        with wave.open(str(FIX)) as f:
            with self.assertRaises(InterruptedError):signal_cues(f,[Cue(100,200,'bad')],event)
    def test_quiet_nonzero_not_rejected(self):
        path=self.root/'quiet.wav'
        with wave.open(str(path),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(b'\x00\x00'*800+b'\x01\x00'+b'\x00\x00'*799)
        with wave.open(str(path)) as f:self.assertEqual(signal_cues(f,[Cue(0,100,'quiet')]),[Cue(0,100,'quiet')])
    def test_worker_integration(self):
        from vnvoice.dialogue_recovery import recognize_timeline_regions
        class Ledger(RecoveryLedger):
            def __init__(self,mode):super().__init__(mode);self.n=0
            def stage(self,*a):
                self.n+=1
                return DecodeBudget(2,10) if self.n==1 else DecodeBudget(1,3)
        def prepare(source,wav,**kw):shutil.copyfile(source,wav);return {}
        model=self.root/'model';model.mkdir();(model/'model.bin').write_bytes(b'example')
        m=Model();m.close=lambda **kw:None
        with patch('vnvoice.decoded_audio_cache.prepare_audio',side_effect=prepare),patch('vnvoice.model_manager.inspect_model',return_value={'path':model,'ready':True}),patch('vnvoice.region_asr._LazyRegionModel',return_value=m),patch('vnvoice.recovery_policy.RecoveryLedger',Ledger):
            first=recognize_timeline_regions(FIX,REGIONS,'en','small',checkpoint_dir=self.root/'asr_checkpoints',recovery_mode='balanced',resume_key=KEY)
            self.assertEqual(first.context_resume_report['deferred'],1)
            m.calls.clear()
            second=recognize_timeline_regions(FIX,TARGET,'en','small',checkpoint_dir=self.root/'asr_checkpoints',recovery_mode='balanced',resume_key=KEY)
            self.assertEqual(second.context_resume_report['resumed'],1)
            self.assertEqual(m.calls,[24960])
            self.assertEqual(second.recovery_attempt_windows,TARGET)
if __name__=='__main__':unittest.main()
