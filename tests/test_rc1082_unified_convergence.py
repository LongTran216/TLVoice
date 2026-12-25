"""Deterministic source-level safety and residual routing tests."""
import math,random,tempfile,unittest,wave,threading
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.video_tools import Cue
from vnvoice.recovery_convergence import Convergence,residual_plan,pending_windows,reconcile_independent
from vnvoice.recognition_quality_controller import final_quality,quality_issues
from vnvoice.recognition_outcome import classify
from vnvoice.speech_workspace import coverage_snapshot,coverage_rows
from vnvoice.subtitle_completion import completion_status
from vnvoice.recall_verifier import confirm_pending,select_pending
from vnvoice.recall_alignment import recover_aligned
from vnvoice.unified_verification import VerificationDirector
from vnvoice.interval_geometry import union,subtract

def row(a,b,text='xin chào'):
    return S(start=a,end=b,text=text,words=[],avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)

def report():
    return dict(acoustic_view_routing={},independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])

class Verifier:
    calls=0
    def create_stream(self):return S(accept_waveform=lambda *a:None,result=S(text='xin chào'))
    def decode_stream(self,s):self.calls+=1

class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.wav=Path(temp.name)/'test.wav'
    def pcm(self,value=1000):
        with wave.open(str(self.wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(value.to_bytes(2,'little',signed=True)*32000)
    def test_micro_exact(self):
        c={'speech_spans':[(0,17264)]}
        q=final_quality([Cue(0,1000,'x')],c)
        self.assertEqual(q['micro_residual']['samples'],1264)
        self.assertEqual(q['all_residual']['samples'],1264)
        self.assertEqual(q['recommended_action'],'review_timecode')
        self.assertIn('dưới 80 ms',quality_issues(q)[0][2])
    def test_three_buckets_partition(self):
        q=final_quality([],{'speech_spans':[(0,79),(100,1700),(2000,5200)]})
        self.assertEqual(q['all_residual']['samples'],4879)
        self.assertEqual([q[k]['samples'] for k in ('micro_residual','short_residual','uncovered')],[79,1600,3200])
    def test_missing_map_action(self):
        for spans in (None,[],{},'broken',[(2,1)],[(True,1)]):
            q=final_quality([Cue(0,1000,'x')],{'speech_spans':spans})
            self.assertIn('speech_map_unverified',q['reason_codes'])
            self.assertEqual(q['recommended_action'],'review_speech_map')
    def test_fragmented_parent(self):
        r={'unresolved':[dict(start=0,end=.05,reason='inference_budget'),
                         dict(start=.05,end=.1,reason='independent_partial_coverage'),
                         dict(start=.1,end=.15,reason='ctc_partial_coverage')]}
        q=Convergence([(0,3200)],[]).finish(r)
        self.assertEqual(q['action_samples'],{'continue_checkpoint':800,'review_residual':1600,'review_original_audio':800})
        self.assertTrue(all(x['parent_end_sample']==3200 for x in q['intervals']))
    def test_short_explicit_budget_retained(self):
        q=residual_plan([(0,800)],{'unresolved':[dict(start=0,end=.05,reason='inference_budget')]})
        self.assertEqual(q['action_samples'],{'continue_checkpoint':800})
    def test_silence_priority(self):
        q=final_quality([],{'speech_spans':[(0,8000)],'recall_audit':{'unresolved':[dict(start=0,end=.5,reason='candidate_pcm_zero'),dict(start=0,end=.5,reason='inference_budget')]}})
        self.assertEqual(q['recommended_action'],'review_acoustic_evidence')
        self.assertEqual(q['residual_plan']['action_samples'],{'inspect_source':8000})
    def test_coverage_recomputed_after_edit(self):
        q=final_quality([Cue(0,1000,'x')],{'speech_spans':[(0,16000)],'recall_audit':{'convergence':{'action_samples':{'continue_checkpoint':16000}},'unresolved':[dict(start=0,end=1,reason='inference_budget')]}})
        self.assertFalse(q['residual_plan']['action_samples'])
        self.assertNotIn('verification_pending',q['reason_codes'])
    def test_manual_geometry_exact(self):
        q=completion_status([(0,1000)],[Cue(79,921,'x')])
        self.assertEqual(q['short_gaps'],((0,79),(921,1000)))
        self.assertEqual(q['raw_missing_ms'],158)
    def test_pending_content_not_discovery(self):
        r={'independent_pending_windows':pending_windows([(0,.5,[]),(.5,1,[[row(.5,1)]])])}
        rows=[Cue(0,1000,'x')];reconcile_independent(r,rows,cues=True)
        self.assertEqual(r['independent_budget_remaining'],0)
        self.assertEqual(r['independent_covered_retired'],1)
        self.assertEqual(len(r['independent_review_windows']),1)
        self.assertIn('lexical_review',final_quality(rows,{'speech_spans':[(0,16000)],'recall_audit':r})['reason_codes'])
        reconcile_independent(r,rows,cues=True)
        self.assertEqual(len(r['independent_review_windows']),1)
    def test_pending_merge_confirmation(self):
        items=pending_windows([(0,1,[]),(0,1,[[row(.1,.9)]])])
        self.assertEqual(items,[dict(start=0,end=1,confirmation=True)])
    def test_uncovered_pending_preserved(self):
        r={'independent_pending_windows':pending_windows([(0,1,[]),(1,2,[[row(1,2)]])])}
        reconcile_independent(r,[Cue(0,500,'x')],cues=True)
        self.assertEqual(r['independent_budget_remaining'],2)
    def test_stale_confirmation_review_no_call(self):
        self.pcm();m=Verifier();r=report()
        chosen,spare=select_pending([(0,1,[[row(0,1)]])],[row(0,1,'old')],VerificationDirector(60,True),r)
        self.assertFalse(chosen);self.assertFalse(spare)
        self.assertEqual(len(r['independent_review_windows']),1)
        self.assertEqual(m.calls,0)
    def test_confirmation_stale_after_first_decode(self):
        self.pcm();m=Verifier();r=report()
        out=confirm_pending([],[(0,1,[[row(0,1)]]),(.2,.8,[[row(.2,.8)]])],self.wav,m,r)
        self.assertEqual(len(out),1);self.assertEqual(m.calls,1)
        self.assertTrue(r['independent_review_windows'][0]['confirmation'])
    def test_nontransitive_timing_conflict(self):
        self.pcm();r=report();m=Verifier()
        out=confirm_pending([],[(0,2,[[row(.3,.6)],[row(0,.3)],[row(.6,.9)]])],self.wav,m,r)
        self.assertEqual(out,[]);self.assertEqual(r['independent_timing_conflicts'],1)
    def test_ctc_zero_avoids_decode(self):
        self.pcm(0);r=report()
        r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='xin chào',independent_checked=True)]
        self.assertFalse(recover_aligned([],self.wav,r,lambda *_:self.fail('CTC on zero target')))
        self.assertEqual(r['ctc_zero_target_avoided'],1)
    def test_ctc_nonzero_keeps_output(self):
        self.pcm();r=report();r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='xin chào',independent_checked=True)]
        self.assertEqual(recover_aligned([],self.wav,r,lambda *_:(200,700)),[Cue(200,700,'xin chào')])
    def test_ctc_cancel(self):
        self.pcm(0);r=report();r['unresolved']=[dict(start=0,end=1,reason='independent_only_no_verified_timecode',independent='x',independent_checked=True)]
        e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):recover_aligned([],self.wav,r,lambda *_:None,cancel=e)
    def test_partition_random(self):
        rng=random.Random(1082)
        for _ in range(200):
            gaps=union([(a:=rng.randrange(5000),a+rng.randrange(1,500)) for _ in range(12)])
            obs=[dict(start=a/16000,end=(a+rng.randrange(1,500))/16000,reason='inference_budget') for a in [rng.randrange(5000) for _ in range(10)]]
            q=residual_plan(gaps,{'unresolved':obs})
            self.assertEqual(sum(q['action_samples'].values()),sum(b-a for a,b in gaps))
            self.assertEqual(union([(x['start_sample'],x['end_sample']) for x in q['intervals']]),gaps)
    def test_bounded_geometry(self):
        q=final_quality([],{'speech_spans':[(i*2,i*2+1) for i in range(1000)]})
        self.assertEqual(q['micro_residual']['samples'],1000)
        self.assertTrue(q['micro_residual']['truncated'])
        self.assertEqual(len(q['micro_residual']['regions_samples']),256)
        self.assertEqual(sum(q['residual_plan']['action_samples'].values()),1000)
    def test_no_false_completion(self):
        r=classify([Cue(0,1000,'x')],{'speech_spans':[(0,16000)]})
        self.assertEqual(r['outcome'],'needs_review')


class WorkspaceTests(unittest.TestCase):
    def stamp(self):
        return dict(schema=1,signature=['source',1,2,3,4],mode='adaptive',duration_ms=2000,spans_ms=[(0,2000)])
    def test_bound_handoff(self):
        from vnvoice.completion_guidance import attach_guidance,current_guidance,review_ranges,workspace_recommendation
        import json
        cues=[Cue(0,2000,'x')]
        q=final_quality(cues,{'speech_spans':[(0,32000)],'recall_audit':{'independent_review_windows':[dict(start=.5,end=1,confirmation=True)]}})
        stamp=attach_guidance(self.stamp(),cues,q)
        g=current_guidance(json.loads(json.dumps(stamp)),cues)
        self.assertEqual(g['action'],'review_original_audio')
        self.assertEqual(review_ranges({'recognition_guidance':g}),[(500,1000,'Bằng chứng ASR chưa xác minh')])
        self.assertEqual(workspace_recommendation(g,[('residual','',''),('audit','','')],('audit',''))[0],'residual')
        self.assertIsNone(current_guidance(stamp,[Cue(0,2000,'edited')]))
        self.assertIsNone(current_guidance(stamp,[Cue(0,2000,'x',speaker='B')]))
        self.assertIsNone(current_guidance(dict(stamp,spans_ms=[(0,1900)]),cues))
    def test_source_changed(self):
        from vnvoice.completion_guidance import attach_guidance,current_guidance
        cues=[Cue(0,1000,'x')]
        q=final_quality(cues,{'speech_spans':[(0,32000)]})
        stamp=attach_guidance(self.stamp(),cues,q)
        self.assertIsNone(current_guidance(dict(stamp,signature=['other',1,2,3,4]),cues))
    def test_mixed_has_priority(self):
        from vnvoice.completion_guidance import workspace_recommendation
        g={'action':'review_timecode','reasons':['timing_candidates']}
        self.assertEqual(workspace_recommendation(g,[('timing','',''),('mixed_continue','','')],('mixed_continue','session')),('mixed_continue','session'))
    def test_gate_micro_blocks(self):
        from vnvoice.subtitle_quality_gate import evaluate,resolution
        status=completion_status([(0,1000)],[Cue(0,999,'x')])
        gate=evaluate(status,{}, {0:'match'}, {},{'unchanged':1},[],{'total':1},1,1)
        self.assertFalse(gate['ready'])
        self.assertEqual(resolution(gate,[('residual','',''),('timing','','')],('timing',''),status,{'unchanged':1},{},{} )[0],'residual')
    def test_all_ranges_and_context(self):
        from vnvoice.completion_guidance import review_ranges,audition_bounds
        status=completion_status([(0,2000)],[Cue(79,1200,'x'),Cue(1300,1999,'y')])
        self.assertEqual([(a,b) for a,b,_ in review_ranges(status)],[(0,79),(1200,1300),(1999,2000)])
        self.assertEqual(audition_bounds(1999,2000,2000),(1749,2000))
    def test_placeholder_parity(self):
        c=[Cue(0,1000,'Phụ đề mới')]
        self.assertEqual(final_quality(c,{'speech_spans':[(0,16000)]})['all_residual']['samples'],16000)
        self.assertEqual(completion_status([(0,1000)],c)['raw_missing_ms'],1000)
    def test_final_hybrid_reconciles_deferred_discovery(self):
        cues=[Cue(0,1000,'x')]
        r={'convergence':{},'independent_pending_windows':[dict(start=0,end=1,confirmation=False)],'independent_budget_remaining':1}
        q=final_quality(cues,{'speech_spans':[(0,16000)],'recall_audit':r})
        self.assertEqual(q['independent_budget_remaining'],0)
        self.assertEqual(r['independent_budget_remaining'],1)
        self.assertNotIn('verification_pending',q['reason_codes'])

if __name__=='__main__':unittest.main()
