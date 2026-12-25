import unittest, tempfile, wave, threading
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.asr_recovery import recover_gaps
from vnvoice.recognition_outcome import classify
from vnvoice.recognition_quality_controller import final_quality
from vnvoice.video_tools import Cue

class Model:
    def __init__(self): self.calls=[]
    def transcribe(self,x,**kw):
        self.calls.append(len(x))
        return iter([S(start=0.,end=len(x)/16000,text='xin chào',words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)]),None

class Quality(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)/'pcm.wav';self.cache=Path(tmp.name)/'cache'
    def pcm(self,parts):
        with wave.open(str(self.p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            for n,v in parts:f.writeframes(v.to_bytes(2,'little',signed=True)*n)
    def recover(self,spans,rows=(),**kw):
        m=Model();r={}
        out=recover_gaps(m,self.p,rows,'vi',30,{'beam_size':4},speech_spans=spans,fraction=2,report=r,**kw)
        return out,m.calls,r
    def test_zero_vad(self):
        self.pcm([(16000,0)])
        out,c,r=self.recover([(0,16000)])
        self.assertEqual((out,c,r['digital_silence_skipped'],r['unresolved']),([],[],1,1))
        self.assertEqual(r['status'],'partial')
    def test_nonzero_one_lsb_kept(self):
        self.pcm([(16000,1)])
        out,c,r=self.recover([(0,16000)])
        self.assertEqual(len(out),1);self.assertEqual(c,[16000,16000])
        self.assertEqual(r['digital_silence_skipped'],0)
    def test_negative_one_lsb_kept(self):
        self.pcm([(16000,-1)])
        self.assertEqual(len(self.recover([(0,16000)])[0]),1)
    def test_context_does_not_hide_zero_target(self):
        self.pcm([(8000,1),(6400,0),(16000,1)])
        old=S(start=0.,end=.5,text='trước')
        out,c,r=self.recover([(0,14400)],[old])
        self.assertEqual(out,[old]);self.assertFalse(c);self.assertEqual(r['digital_silence_samples'],6400)
    def test_silence_no_cache(self):
        self.pcm([(16000,0)])
        for _ in range(2):
            out,c,r=self.recover([(0,16000)],checkpoint=self.cache)
            self.assertFalse(out or c);self.assertEqual(r['unresolved'],1)
        self.assertFalse(list(self.cache.rglob('*.json')))
    def test_cancel(self):
        self.pcm([(16000,0)]);e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):self.recover([(0,16000)],cancel=e)
    def test_legacy_gate_zero(self):
        self.pcm([(16000,0)]);m=Model();r={}
        out=recover_gaps(m,self.p,[],'vi',1,{'beam_size':4},gate=lambda x:[(0,16000)],report=r)
        self.assertFalse(out or m.calls);self.assertEqual(r['unresolved'],1)
    def test_short_tail_preserved(self):
        total=15*16000+1600;self.pcm([(total,1),(16000*15,0)])
        out,c,r=self.recover([(0,total)])
        self.assertEqual(len(out),2);self.assertEqual(sum(c),2*total)
        self.assertAlmostEqual(out[-1].end,total/16000);self.assertEqual(r['unresolved'],0)
    def test_no_extra_split_exact(self):
        self.pcm([(240000,1),(240000,0)])
        out,c,r=self.recover([(0,240000)])
        self.assertEqual(c,[240000,240000]);self.assertEqual(len(out),1)
    def test_final_residual(self):
        c={'speech_spans':[(0,32000)]}
        r=classify([Cue(0,1000,'xin chào')],c)
        self.assertEqual(r['outcome'],'incomplete');self.assertIn('recover_missing_regions',r['next_actions'])
        self.assertEqual(c['quality_control']['uncovered']['samples'],16000)
    def test_short_residual(self):
        c={'speech_spans':[(0,17600)]}
        r=classify([Cue(0,1000,'xin chào')],c)
        self.assertEqual(r['outcome'],'needs_review');self.assertIn('listen_short_regions',r['next_actions'])
        self.assertEqual(c['quality_control']['short_residual']['samples'],1600)
    def test_small_residual_not_promoted(self):
        c={'speech_spans':[(0,17279)]}
        self.assertEqual(final_quality([Cue(0,1000,'x')],c)['short_residual']['count'],0)
    def test_overlapping_cues_no_double_count(self):
        c={'speech_spans':[(0,48000),(32000,64000)]}
        q=final_quality([Cue(0,1000,'x'),Cue(500,2000,'y')],c)
        self.assertEqual(q['uncovered']['samples'],32000)
    def test_empty_text_not_coverage(self):
        self.assertEqual(final_quality([Cue(0,2000,' ')],{'speech_spans':[(0,32000)]})['uncovered']['samples'],32000)
    def test_missing_empty_malformed_map(self):
        for spans,state in [(None,'not_available'),([],'empty'),([(4,2)],'invalid'),([('x',3)],'invalid')]:
            self.assertEqual(final_quality([],{'speech_spans':spans})['map_state'],state)
    def test_timing_review(self):
        c={'timecode_intelligence':{'final_timing_audit':{'status':'completed','unresolved_tail_count':2}}}
        r=classify([1],c);self.assertIn('timing_candidates',r['reason_codes']);self.assertIn('review_timecode',r['next_actions'])
    def test_ctc_unavailable(self):
        r=classify([1],{'timecode_intelligence':{'ctc_status':'unsupported_language'}})
        self.assertIn('timing_unverified',r['reason_codes'])
    def test_ctc_budget(self):
        r=classify([1],{'timecode_intelligence':{'ctc_deferred':3}})
        self.assertEqual(r['outcome'],'paused')
    def test_independent_budget(self):
        r=classify([1],{'recall_audit':{'independent_budget_deferred':1}})
        self.assertEqual(r['outcome'],'paused')
    def test_legacy_deferred_action(self):
        r=classify([1],{'recognition_performance':{'retry_selection':{'deferred':1}}})
        self.assertIn('continue_verified_checkpoint',r['next_actions'])
    def test_bounded_report(self):
        q=final_quality([],{'speech_spans':[(i*6400,i*6400+3200) for i in range(400)]})
        self.assertEqual(q['uncovered']['count'],400);self.assertEqual(len(q['uncovered']['regions_samples']),256);self.assertTrue(q['uncovered']['truncated'])
    def test_no_false_completion(self):
        self.assertEqual(classify([Cue(0,1000,'x')],{'speech_spans':[(0,16000)]})['outcome'],'needs_review')

    def test_quality_report_in_vietnamese(self):
        from vnvoice.recognition_quality_controller import quality_issues
        q=final_quality([Cue(0,1000,'x')],{'speech_spans':[(0,17600)],'timecode_intelligence':{'ctc_deferred':1}})
        issues=quality_issues(q)
        self.assertEqual(len(issues),2)
        self.assertTrue(all(i[0]==0 for i in issues))
        self.assertIn('80–199 ms',issues[0][2])

    def test_no_external_coverage_preserves_outcome(self):
        from vnvoice.recognition_outcome import guarded_recognition, recognition_outcome, InternalCoverage
        self.pcm([(16000,1)])
        @guarded_recognition
        def fn(video_path,coverage_out=None,return_words=False):
            if return_words:
                self.assertIsNone(coverage_out)
                return []
            self.assertIsInstance(coverage_out,InternalCoverage)
            coverage_out['recovered_audio']=True
            return [Cue(0,1000,'x')]
        self.assertEqual(recognition_outcome(fn(self.p))['outcome'],'incomplete')
        self.assertIsNone(recognition_outcome(fn(self.p,return_words=True)))
