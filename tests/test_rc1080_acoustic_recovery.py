import unittest, tempfile, wave, threading
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np
from vnvoice.acoustic_recovery_views import AcousticViews, counters, contains_signal
from vnvoice.pipeline_recovery import recover_selectively
from vnvoice.asr_recovery import recover_gaps
from vnvoice.recognition_recovery_state import can_publish_gap_checkpoint
from vnvoice.recognition_outcome import classify
from vnvoice.recognition_report import recognition_diagnostics
from vnvoice.recall_verifier import confirm_pending
from vnvoice.asr_checkpoint import save_stage
from hashlib import sha256

def row(a,b,text='xin chào',score=-.1):
    return S(start=a,end=b,text=text,words=[],avg_logprob=score,no_speech_prob=.05,compression_ratio=1.)
class Engine:
    def __init__(self,answers):self.answers=iter(answers);self.calls=[]
    def transcribe(self,x,**kw):
        self.calls.append((len(x),kw['beam_size'],float(np.linalg.norm(x))))
        return iter(next(self.answers)),S(language='vi')
def tone(freq,level=.3,seconds=1):
    return (level*np.sin(2*np.pi*freq*np.arange(round(16000*seconds))/16000)).astype(np.float32)

class Recovery(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.wav=self.root/'a.wav';self.cp=self.root/'cache'
    def write(self,a):
        x=np.asarray(a);pcm=np.round(x*32767).astype('<i2')
        with wave.open(str(self.wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(pcm.tobytes())
        return pcm.astype(np.float32)/32768
    def run_selective(self,m,spans,**kw):
        with wave.open(str(self.wav)) as f:duration=f.getnframes()/16000
        return recover_selectively(m,self.wav,[],'vi',duration,{'beam_size':3},spans,high_recall=True,adaptive_gaps=True,**kw)
    def test_signal_exact(self):
        x=np.zeros(16000,np.float32);x[500]=1/32768
        self.assertFalse(contains_signal(x,0,.02))
        self.assertTrue(contains_signal(x,500/16000,501/16000))
        self.assertFalse(contains_signal(x,-1,1))
        self.assertFalse(contains_signal(x,0,2))
    def test_fractional_cells(self):
        x=np.zeros(16000);x[500]=1
        self.assertTrue(contains_signal(x,500.5/16000,501.1/16000))
    def test_inband_no_filter(self):
        a=tone(440);r=counters();v=AcousticViews(a,r);x,_=v.first();y,n=v.confirm(x)
        self.assertEqual(n,'raw');self.assertTrue(np.array_equal(a,y));self.assertEqual(r['filter_computations'],0)
        self.assertEqual(r['same_pcm_distinct_beam'],1)
    def test_low_level_not_erased(self):
        a=tone(440,.0001);r=counters();v=AcousticViews(a,r);x,_=v.first();self.assertTrue(np.array_equal(a,x))
    def test_low_freq_filter_rejected(self):
        a=tone(25);r=counters();v=AcousticViews(a,r);x,n=v.first()
        self.assertEqual(n,'gain');self.assertGreater(np.linalg.norm(x),0);self.assertEqual(r['filter_rejected'],1)
        v.confirm(x);self.assertEqual(r['filter_computations'],1)
    def test_mixed_noise_filter_retained(self):
        a=tone(30,.3)+tone(440,.18);r=counters();v=AcousticViews(a,r);x,n=v.first()
        self.assertEqual(n,'band-gain');self.assertEqual(r['first_band'],1)
        y,n=v.confirm(x);self.assertEqual(n,'raw');self.assertTrue(np.array_equal(a,y));self.assertEqual(r['filter_computations'],1)
    def test_normal_confirmation_two_beams(self):
        self.write(tone(440));m=Engine([[row(0,1)]]*2)
        out,r=self.run_selective(m,[(0,16000)])
        self.assertEqual(len(out),1);self.assertEqual([c[1] for c in m.calls],[3,4])
        self.assertEqual(r['acoustic_view_routing']['filter_computations'],0)
    def test_weak_persistent_checkpoint_retried(self):
        a=self.write(tone(440));key=sha256(memoryview(a).cast('B')).hexdigest()
        save_stage(self.cp,'rc149-0-16000-gain-3',[],'vi',1.,upstream=key)
        m=Engine([[row(0,1)]]*2)
        out,r=self.run_selective(m,[(0,16000)],checkpoint=self.cp)
        self.assertEqual(len(out),1);self.assertEqual(r['acoustic_view_routing']['stale_weak_checkpoint_rejected'],1)
        m=Engine([]);again,r=self.run_selective(m,[(0,16000)],checkpoint=self.cp)
        self.assertEqual(len(again),1);self.assertFalse(m.calls);self.assertEqual(r['cache_hits'],2)
    def test_new_empty_not_persisted(self):
        self.write(tone(440));m=Engine([[],[]])
        out,r=self.run_selective(m,[(0,16000)],checkpoint=self.cp)
        self.assertFalse(out);self.assertFalse(list(self.cp.rglob('*.json')))
        self.assertEqual(r['acoustic_view_routing']['weak_checkpoint_not_saved'],2)
    def test_weak_score_not_persisted(self):
        self.write(tone(440));m=Engine([[row(0,1,score=-1.5)]]*2)
        out,r=self.run_selective(m,[(0,16000)],checkpoint=self.cp)
        self.assertFalse(out);self.assertFalse(list(self.cp.rglob('*.json')))
    def test_mixed_window_rejects_silent_row(self):
        self.write(np.r_[tone(440,seconds=.5),np.zeros(8000)])
        candidates=[row(0,.5),row(.5,1,'ma')]
        m=Engine([candidates,candidates])
        out,r=self.run_selective(m,[(0,16000)])
        self.assertEqual([s.text for s in out],['xin chào'])
        self.assertEqual(r['acoustic_view_routing']['silent_rows_rejected'],1)
        self.assertTrue(any(x['reason']=='candidate_pcm_zero' for x in r['unresolved']))
    def test_classic_mixed_window_rejects_silent_row(self):
        self.write(np.r_[tone(440,seconds=.5),np.zeros(8000)])
        candidates=[row(0,.5),row(.5,1,'ma')]
        r={};out=recover_gaps(Engine([candidates,candidates]),self.wav,[],'vi',1,{'beam_size':3},speech_spans=[(0,16000)],fraction=2,report=r)
        self.assertEqual([s.text for s in out],['xin chào'])
        self.assertEqual(r['digital_silent_rows_rejected'],1)
    def test_whole_zero_no_asr(self):
        self.write(np.zeros(16000));m=Engine([])
        out,r=self.run_selective(m,[(0,16000)])
        self.assertFalse(out or m.calls);self.assertEqual(r['unresolved'][0]['reason'],'vad_pcm_zero_conflict')
    def test_independent_zero_window(self):
        self.write(np.zeros(16000));r=dict(acoustic_view_routing={},unresolved=[dict(start=0,end=1)],independent_checked=0,independent_recovered=0,recovered=0)
        out=confirm_pending([],[(0,1,[])],self.wav,None,r,adaptive=True)
        self.assertFalse(out);self.assertEqual(r['independent_pcm_zero_skipped'],1)
    def test_independent_zero_candidate(self):
        self.write(np.r_[tone(440,seconds=.5),np.zeros(8000)])
        r=dict(acoustic_view_routing={},unresolved=[dict(start=0,end=1)],independent_checked=0,independent_recovered=0,recovered=0)
        out=confirm_pending([],[(0,1,[[row(.5,1)]])],self.wav,None,r,adaptive=True)
        self.assertFalse(out);self.assertEqual(r['independent_silent_views_rejected'],1)
    def test_aggregate_rejected(self):
        self.assertFalse(can_publish_gap_checkpoint(dict(status='checked',deferred=0,unresolved=0,budget_denied=0,digital_silent_rows_rejected=1),{}))
    def test_outcome_conflict(self):
        result=classify([1],{'recall_audit':{'acoustic_view_routing':{'silent_rows_rejected':1}}})
        self.assertEqual(result['outcome'],'incomplete')
    def test_report(self):
        r=recognition_diagnostics({'recall_audit':{'acoustic_view_routing':{'filter_rejected':1,'silent_rows_rejected':2}}})
        self.assertEqual(r['recall_audit']['acoustic_view_routing']['silent_rows_rejected'],2)
    def test_cancel_before_decode(self):
        self.write(tone(440));e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):self.run_selective(Engine([]),[(0,16000)],cancel=e)
