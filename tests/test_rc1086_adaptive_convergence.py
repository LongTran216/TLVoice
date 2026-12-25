"""Real PCM, scripted decoders, exact residual and route accounting."""
import tempfile, unittest, wave
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np
from vnvoice.pipeline_recovery import recover_selectively
from vnvoice.recall_verifier import confirm_pending
from vnvoice.recovery_convergence import residual_plan
from vnvoice.recognition_quality_controller import final_quality
from vnvoice.video_tools import Cue
from vnvoice.completion_guidance import attach_guidance, current_guidance, workspace_recommendation
from test_rc1080_acoustic_recovery import Engine,row
from test_rc1081_convergence import Verifier,report

def tokens(a=.1,b=.7):
    r=row(0,1,'real ghost')
    r.words=[S(start=a,end=.4,word='real',probability=.9),S(start=b,end=.9,word=' ghost',probability=.9)]
    return r

class ConvergenceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.wav=Path(t.name)/'audio.wav'
        self.write()
    def write(self, active=8000):
        with wave.open(str(self.wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            f.writeframes(b'\x01\x00'*active+bytes((16000-active)*2))
    def run_recovery(self,m):
        p=[]
        out,r=recover_selectively(m,self.wav,[],'en',1,{'beam_size':3},[(0,16000)],high_recall=True,adaptive_gaps=True,pending=p)
        return out,r,p
    def test_pcm_token_preflight_saves_confirmation(self):
        m=Engine([[tokens()]])
        out,r,p=self.run_recovery(m)
        self.assertEqual(out,[])
        self.assertEqual(len(m.calls),1)
        self.assertEqual(r['pcm_confirmation_skipped'],1)
        self.assertEqual(r['pcm_confirmation_avoided_seconds'],1.)
        self.assertEqual(p,[(0.,1.,[])])
        self.assertTrue(any(x['reason']=='candidate_pcm_zero' and x['start']==.7 and x['end']==.9 for x in r['unresolved']))
    def test_confirmation_silent_token_veto(self):
        good=tokens(b=.41);good.words[-1].end=.49
        bad=tokens()
        m=Engine([[good],[bad]])
        out,r,p=self.run_recovery(m)
        self.assertEqual(out,[])
        self.assertEqual(len(m.calls),2)
        self.assertTrue(any(x['reason']=='candidate_pcm_zero' for x in r['unresolved']))
    def test_quiet_token_preserved(self):
        self.write(16000)
        m=Engine([[tokens()],[tokens()]])
        out,r,_=self.run_recovery(m)
        self.assertEqual(len(out),1)
        self.assertEqual(len(m.calls),2)
    def test_independent_rejects_token_before_engine(self):
        r=report((0,1)); verifier=Verifier('real ghost')
        out=confirm_pending([],[(0,1,[[tokens()]])],self.wav,verifier,r)
        self.assertEqual(out,[]);self.assertEqual(verifier.calls,0)
        self.assertEqual(r['independent_route_outcomes'],{'inspect_source':1})
        q=residual_plan([(0,16000)],r)
        self.assertEqual(q['action_samples']['inspect_source'],3200)
    def test_independent_zero_retained(self):
        self.write(0)
        r=report((0,1)); verifier=Verifier()
        confirm_pending([],[(0,1,[])],self.wav,verifier,r)
        self.assertEqual(verifier.calls,0)
        self.assertEqual(residual_plan([(0,16000)],r)['action_samples'],{'inspect_source':16000})
    def test_alignment_before_historical_budget(self):
        r=report(); r['unresolved']=[dict(start=0,end=1,reason='inference_budget')]
        confirm_pending([],[(0,1,[])],self.wav,Verifier('new'),r)
        # Both original scheduling evidence and new alignment evidence survive.
        self.assertEqual({x['reason'] for x in r['unresolved']},{'inference_budget','independent_only_no_verified_timecode'})
        self.assertEqual(residual_plan([(0,16000)],r)['action_samples'],{'review_alignment':16000})
    def test_empty_no_gain_handoff(self):
        r=report((0,1)); confirm_pending([],[(0,1,[])],self.wav,Verifier(''),r)
        self.assertEqual(r['independent_route_outcomes'],{'empty_no_gain':1})
        # Empty output is not silence, remains visible with review next action.
        q=final_quality([],dict(speech_spans=[(0,16000)],recall_audit=r))
        self.assertEqual(q['recommended_action'],'review_unresolved_regions')
        stamp=dict(schema=1,signature=[1],mode='adaptive',duration_ms=1000,spans_ms=[(0,1000)])
        g=current_guidance(attach_guidance(stamp,[],q),[])
        self.assertEqual(workspace_recommendation(g,[('recover','',''),('residual','','')],('recover',''))[0],'residual')
    def test_unclassified_gap_still_recoverable(self):
        r=report((0,.5)); r['unresolved'][0]['reason']='independent_empty_no_gain'
        q=final_quality([],dict(speech_spans=[(0,16000)],recall_audit=r))
        self.assertEqual(q['recommended_action'],'recover_missing_regions')
    def test_independent_gain_measured_not_full_window(self):
        self.write(16000)
        r=report((0,1));m=Verifier('xin chào')
        out=confirm_pending([],[(0,1,[[row(.2,.7)]])],self.wav,m,r)
        self.assertEqual(len(out),1)
        self.assertEqual(r['independent_accepted_geometry_samples'],8000)
        self.assertEqual(r['independent_route_outcomes'],{'accepted':1})

    def test_invalid_native_words_not_downgraded(self):
        r=report((0,1)); candidate=tokens()
        candidate.words[0].word='different'
        verifier=Verifier('real ghost')
        out=confirm_pending([],[(0,1,[[candidate]])],self.wav,verifier,r)
        self.assertEqual(out,[])
        self.assertEqual(verifier.calls,0)
        self.assertEqual(r['independent_invalid_word_views'],1)
        self.assertNotIn('independent_silent_views_rejected',r)
        self.assertEqual(r['independent_route_outcomes'],{'content_review':1})
    def test_diagnostics_expose_only_numeric_outcomes(self):
        from vnvoice.recognition_report import recognition_diagnostics
        r=dict(pcm_confirmation_skipped=1,pcm_confirmation_avoided_seconds=1.0,independent_accepted_geometry_samples=8000,independent_route_outcomes={'empty_no_gain':2,'untrusted':'transcript'})
        d=recognition_diagnostics({'recall_audit':r})['recall_audit']
        self.assertEqual(d['pcm_confirmation_skipped'],1)
        self.assertEqual(d['independent_route_outcomes'],{'empty_no_gain':2})
    def test_live_pending_not_suppressed_by_historical_empty(self):
        r=report((0,1));r['unresolved'][0]['reason']='independent_empty_no_gain'
        r['independent_pending_windows']=[dict(start=.5,end=1,confirmation=True)]
        q=residual_plan([(0,16000)],r)
        self.assertEqual(q['action_samples'],{'review_residual':8000,'continue_checkpoint':8000})

if __name__=='__main__':unittest.main()
