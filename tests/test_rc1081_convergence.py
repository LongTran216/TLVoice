import unittest,tempfile,wave,threading
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.recovery_convergence import Convergence,remaining_records,merge_pending
from vnvoice.recall_verifier import select_pending,confirm_pending
from vnvoice.recall_alignment import recover_aligned
from vnvoice.unified_verification import VerificationDirector
from vnvoice.recognition_outcome import classify
from vnvoice.video_tools import Cue
from vnvoice.pipeline_recovery import recover_selectively

def row(a,b,t='xin chào'):
    return S(start=a,end=b,text=t,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
def report(*intervals):
    return dict(acoustic_view_routing={},independent_checked=0,independent_recovered=0,recovered=0,
                unresolved=[dict(start=a,end=b,reason='unconfirmed_candidate') for a,b in intervals])
class Verifier:
    def __init__(self,t='xin chào'):self.t=t;self.calls=0
    def create_stream(self):return S(accept_waveform=lambda *a:None,result=S(text=self.t))
    def decode_stream(self,s):self.calls+=1

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.wav=self.root/'audio.wav'
        self.write([(48000,1000)])
    def write(self,parts):
        with wave.open(str(self.wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            for n,v in parts:f.writeframes(v.to_bytes(2,'little',signed=True)*n)
    def test_exact_duplicate_merge(self):
        x=report((0,1));d=VerificationDirector(60,True);a=row(.2,.8)
        chosen,spare=select_pending([(0,1,[]),(0,1,[[a]]),(0,1,[[row(.2,.8,'khác')]])],[],d,x)
        self.assertEqual(len(chosen),1);self.assertEqual(len(chosen[0][2]),2);self.assertEqual(x['independent_duplicate_windows'],2)
        self.assertEqual(d.report['reserved_regions'],1)
    def test_not_merge_different_bounds(self):
        groups,n=merge_pending([(0,1,[]),(0,1.00001,[])])
        self.assertEqual((len(groups),n),(2,0))
    def test_fully_covered_discovery_skipped(self):
        r=report((0,1));d=VerificationDirector(60,True)
        self.assertEqual(select_pending([(0,1,[])],[row(0,.5),row(.5,1)],d,r),([],[]))
        self.assertEqual(r['independent_covered_windows'],1)
    def test_partial_independent_keeps_two_tails(self):
        r=report((0,1));m=Verifier()
        out=confirm_pending([],[(0,1,[[row(.2,.7)]])],self.wav,m,r,speech_spans=[(0,16000)])
        self.assertEqual(len(out),1);self.assertEqual([(a['start'],a['end']) for a in r['unresolved']],[(0,.2),(.7,1)])
        self.assertTrue(all('independent' not in a for a in r['unresolved']))
    def test_full_independent_no_residual(self):
        r=report((0,1));out=confirm_pending([],[(0,1,[[row(0,1)]])],self.wav,Verifier(),r)
        self.assertEqual(len(out),1);self.assertFalse(r['unresolved'])
    def test_existing_coverage_not_tail(self):
        r=report((0,1));out=confirm_pending([row(0,.2,'old')],[(0,1,[[row(.2,.7)]])],self.wav,Verifier(),r)
        self.assertEqual(len(out),2);self.assertEqual([(a['start'],a['end']) for a in r['unresolved']],[(.7,1)])
    def test_protected_conflict_not_erased(self):
        r=report((0,1));r['unresolved'].append(dict(start=0,end=1,reason='context_boundary_conflict'))
        confirm_pending([],[(0,1,[[row(0,1)]])],self.wav,Verifier(),r)
        self.assertEqual(r['unresolved'][0]['reason'],'context_boundary_conflict')
    def test_newly_covered_discovery_skips(self):
        r=report((0,1),(.2,.8));m=Verifier()
        confirm_pending([],[(0,1,[[row(0,1)]]),(.2,.8,[])],self.wav,m,r)
        self.assertEqual(m.calls,1);self.assertEqual(r['independent_covered_windows'],1)
    def test_vad_only_tails(self):
        t=remaining_records(0,1,[row(.3,.7)],reason='partial',spans=[(3200,12800)])
        self.assertEqual([(a['start'],a['end']) for a in t],[(.2,.3),(.7,.8)])
    def test_empty_vad_fallback(self):
        t=remaining_records(0,1,[row(.2,.8)],reason='partial',spans=[])
        self.assertEqual(len(t),2)
    def test_independent_discovery_creates_ctc_record(self):
        r=report();confirm_pending([],[(0,1,[])],self.wav,Verifier(),r)
        self.assertEqual(r['unresolved'][0]['reason'],'independent_only_no_verified_timecode')
    def ctc_report(self):
        r=report();r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='xin chào',independent_checked=True)]
        return r
    def test_ctc_partial_exact(self):
        r=self.ctc_report();out=recover_aligned([],self.wav,r,lambda *_:(200,700),speech_spans=[(0,16000)])
        self.assertEqual(out,[Cue(200,700,'xin chào')]);self.assertEqual(r['ctc_partial_regions'],2)
        self.assertEqual([(a['start'],a['end']) for a in r['unresolved']],[(0,.2),(.7,1)])
        self.assertTrue(all('independent' not in a for a in r['unresolved']))
    def test_ctc_zero_rejected(self):
        self.write([(8000,0),(40000,1000)])
        r=self.ctc_report();self.assertFalse(recover_aligned([],self.wav,r,lambda *_:(100,300)))
        self.assertEqual(r['ctc_pcm_zero_rejected'],1)
    def test_ctc_already_covered_skipped(self):
        r=self.ctc_report();old=[Cue(0,1000,'old')]
        self.assertEqual(recover_aligned(old,self.wav,r,lambda *_:self.fail('unexpected CTC')),old)
        self.assertEqual(r['ctc_covered_skipped'],1)
    def test_positive_and_negative_geometry(self):
        c=Convergence([(0,16000)],[])
        c.observe('one',[row(0,.5)])
        c.observe('two',[Cue(250,750,'x')],cues=True)
        q=c.finish(report())
        self.assertEqual(q['stages'][1]['net_covered_samples'],0)
        self.assertEqual(q['stages'][1]['newly_covered_samples'],4000)
        self.assertEqual(q['stages'][1]['newly_uncovered_samples'],4000)
    def test_partition_no_double_count(self):
        c=Convergence([(0,16000)],[]);r=report()
        r['unresolved']=[dict(start=0,end=.8,reason='inference_budget'),dict(start=.5,end=1,reason='candidate_pcm_zero')]
        q=c.finish(r)
        self.assertEqual(sum(q['action_samples'].values()),16000);self.assertEqual(q['action_samples']['inspect_source'],8000)
    def test_noise_silence_not_budget(self):
        c=Convergence([(0,16000)],[]);r=report()
        r['unresolved']=[dict(start=0,end=1,reason='candidate_pcm_zero')]
        self.assertEqual(c.finish(r)['action_samples'],{'inspect_source':16000})
    def test_historical_deferred_not_pending(self):
        c=Convergence([(0,16000)],[]);c.observe('independent',[row(0,1)])
        r=report();r['deferred']=1;r['independent_budget_deferred']=1;r['convergence']=c.finish(r)
        result=classify([Cue(0,1000,'x')],{'recall_audit':r,'speech_spans':[(0,16000)]})
        self.assertEqual(result['outcome'],'needs_review')
    def test_pending_budget_retained(self):
        c=Convergence([(0,16000)],[]);r=report();r['independent_pending_windows']=[dict(start=0,end=1)]
        self.assertEqual(c.finish(r)['action_samples'],{'continue_checkpoint':16000})
    def test_small_progress_routes_residual(self):
        # 100 ms accepted in a 2 s target: not sufficient for another Whisper round.
        class M:
            calls=0
            def transcribe(self,*a,**kw):
                self.calls+=1
                return iter([row(0,.1,'xin chào')]),None
        m=M();pending=[]
        out,r=recover_selectively(m,self.wav,[],'vi',3,{'beam_size':3},[(0,32000)],high_recall=True,adaptive_gaps=True,pending=pending)
        self.assertEqual(len(out),1);self.assertEqual(m.calls,2);self.assertEqual(r['followup_no_material_gain'],1)
        self.assertTrue(pending)
    def test_cancel(self):
        e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):confirm_pending([],[(0,1,[])],self.wav,Verifier(),report(),cancel=e)

    def test_independent_text_cannot_choose_timecode(self):
        r=report((0,1))
        out=confirm_pending([],[(0,1,[[row(0,.2)],[row(.7,1)]])],self.wav,Verifier(),r)
        self.assertFalse(out)
        self.assertEqual(r['independent_timing_conflicts'],1)
        self.assertEqual(r['unresolved'][0]['reason'],'independent_only_no_verified_timecode')

    def test_historical_independent_reservation_not_false_pause(self):
        c=Convergence([(0,16000)],[]);c.observe('independent',[row(0,1)])
        r=report();r['convergence']=c.finish(r);r['independent_budget_remaining']=0
        coverage={'recall_audit':r,'speech_spans':[(0,16000)],'unified_verification':{'stages':{'independent':{'deferred':2}}}}
        self.assertEqual(classify([Cue(0,1000,'x')],coverage)['outcome'],'needs_review')
        coverage['recall_audit']['independent_budget_remaining']=1
        self.assertEqual(classify([Cue(0,1000,'x')],coverage)['outcome'],'paused')
        coverage['recall_audit']['independent_budget_remaining']=0
        coverage['unified_verification']['stages']['ctc_timing']={'deferred':1}
        self.assertEqual(classify([Cue(0,1000,'x')],coverage)['outcome'],'paused')
