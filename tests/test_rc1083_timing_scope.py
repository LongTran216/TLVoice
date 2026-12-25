"""RC1083 timing evidence and explicit scan scope, no model or Qt dependency."""
import random, unittest, tempfile
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock
from vnvoice.video_tools import Cue,parse_srt
from vnvoice.cue_timing_evidence import audit_cue_activity,map_profile,current_boundary_targets
from vnvoice.final_timing_audit import audit_final_timing
from vnvoice.recognition_quality_controller import final_quality
from vnvoice.speech_workspace import build_speech_map,speech_map_scope,full_scan_scope,validated_timing_spans
from vnvoice.media_integrity import source_signature
from vnvoice.completion_guidance import attach_guidance,current_guidance,review_ranges,workspace_recommendation
from vnvoice.subtitle_quality_gate import evaluate,resolution
from test_rc1077_recovery_controller import method

FIX=Path(__file__).resolve().parent/'media'/'rc52'
BASE=dict(schema=1,sample_rate=16000,mode='speech_first',duration_seconds=12)
REF=parse_srt((FIX/'reference.srt').read_text(encoding='utf-8-sig'))
SPANS=[(c.start_ms*16,c.end_ms*16) for c in REF]
COV=dict(BASE,speech_spans=SPANS)
SCAN=dict(COV,mode='gap_scan',gap_samples=192000,scanned_samples=192000,avoided_pcm_samples=0,local_quiet_deferred=0)

class Evidence(unittest.TestCase):
    def test_real_pcm_boundary_edges(self):
        cues=[Cue(150,1250,'Wait here.'),*REF[1:]]
        r=audit_final_timing(cues,FIX/'narration.wav',SPANS)
        self.assertEqual((r['onset_candidates'],r['tail_candidates'],r['target_count']),(1,1,2))
        self.assertEqual([v['reason'] for v in r['targets']],['timing_onset','timing_tail'])
        self.assertEqual((cues[0].start_ms,cues[0].end_ms),(150,1250))
        q=final_quality(cues,dict(COV,timecode_intelligence={'final_timing_audit':r}))
        self.assertEqual(q['boundary_evidence'],'current')
        self.assertGreaterEqual(len(q['review_targets']['typed_regions']),2)
        stamp=build_speech_map(COV,FIX/'narration.wav',source_signature(FIX/'narration.wav'))
        g=current_guidance(attach_guidance(stamp,cues,q),cues)
        self.assertTrue(any('biên đầu' in label for _,_,label in review_ranges({'recognition_guidance':g})))
        self.assertIsNone(current_guidance(attach_guidance(stamp,cues,q),list(reversed(cues))))
    def test_stale_and_corrupt_boundary(self):
        r=audit_final_timing(REF,FIX/'narration.wav',SPANS)
        self.assertEqual(current_boundary_targets([Cue(0,500,'different'),*REF],r)[0],'stale')
        r['targets']=[dict(row=0,start_sample=0,end_sample=100,reason=[])]
        self.assertEqual(current_boundary_targets(REF,r)[0],'invalid')
    def test_no_and_low_activity(self):
        cues=[*REF,Cue(4000,5000,'candidate'),Cue(0,600,'early')]
        q=final_quality(cues,COV)
        self.assertEqual((q['cue_activity']['no_activity'],q['cue_activity']['low_activity']),(1,1))
        self.assertIn('cue_acoustic_review',q['reason_codes'])
        self.assertEqual(q['review_targets']['count'],2)
        self.assertEqual(final_quality(REF,COV)['cue_activity']['no_activity'],0)
    def test_partial_never_negative(self):
        for c in (dict(COV,mode='gap_scan'),dict(COV,mode='unknown'),{'speech_spans':SPANS}):
            q=final_quality([Cue(4000,5000,'x')],c)
            self.assertEqual(q['cue_activity']['checked'],0)
            self.assertNotIn('cue_acoustic_review',q['reason_codes'])
    def test_invalid_map_units(self):
        for c in (dict(COV,speech_spans=[(0,192001)]),dict(COV,sample_rate=True),dict(COV,schema=True),dict(COV,duration_seconds=True),dict(COV,recovered_audio=True)):
            self.assertEqual(map_profile(c)[0],'invalid')
    def test_exact_geometry(self):
        rng=random.Random(1083)
        for _ in range(100):
            spans=[(i*1600,i*1600+rng.randint(1,1599)) for i in range(10)]
            a,b=sorted(rng.sample(range(1000),2))
            if b-a<100:continue
            r=audit_cue_activity([Cue(a,b,'x')],spans,16000,'full')
            overlap=sum(max(0,min(b*16,y)-max(a*16,x)) for x,y in spans)
            self.assertEqual(r['no_activity'],int(overlap==0))
            self.assertEqual(r['low_activity'],int(0<overlap*2<(b-a)*16))
    def test_bounded_and_readonly(self):
        cues=[Cue(4000,5000,str(i)) for i in range(400)]
        q=final_quality(cues,COV)
        self.assertEqual(q['cue_activity']['no_activity'],400)
        self.assertEqual(len(q['cue_activity']['targets']),256)
        self.assertTrue(q['review_targets']['truncated']);self.assertFalse(q['review_targets']['count_exact'])
    def test_guidance_clips_and_ignores_malformed(self):
        stamp=build_speech_map(COV,FIX/'narration.wav',source_signature(FIX/'narration.wav'))
        self.assertIs(attach_guidance(stamp,REF,{'recommended_action':[]}),stamp)
        q={'recommended_action':'review_original_audio','reason_codes':['cue_acoustic_review',[]],
           'review_targets':{'regions_samples':[[191990,193000],[200000,210000]],'typed_regions':[]}}
        g=current_guidance(attach_guidance(stamp,REF,q),REF)
        self.assertEqual(g['review_windows'],[[11999,12000]])
    def test_scope_and_timing(self):
        p=FIX/'narration.wav';sig=source_signature(p)
        stamp=build_speech_map(SCAN,p,sig)
        self.assertEqual(speech_map_scope(stamp),'partial')
        self.assertIsNone(validated_timing_spans(stamp,p,12000))
        stamp['evidence_scope']='full'
        self.assertEqual(len(validated_timing_spans(stamp,p,12000)),3)
        stamp['evidence_scope']='corrupt'
        self.assertEqual(speech_map_scope(stamp),'unknown')
    def test_full_scan_coverage_proof(self):
        self.assertEqual(full_scan_scope(SCAN),'full')
        for update in ({'gap_samples':191984},{'scanned_samples':100},{'local_quiet_deferred':1},{'reused_evidence_samples':16},{'scanned_samples':True}):
            self.assertEqual(full_scan_scope(dict(SCAN,**update)),'partial')
    def test_gate_and_guidance_priorities(self):
        actions=[('scan_full','',''),('residual','',''),('audit','',''),('timing','','')]
        status={'gaps':(), 'total_ms':1000,'speech_map_scope':'partial'}
        g=evaluate(status,{}, {},{},None,[],None,0,1)
        self.assertFalse(g['ready'])
        fallback=resolution(g,actions,('timing',''),status,None,{},None)
        self.assertEqual(fallback[0],'scan_full')
        self.assertEqual(workspace_recommendation({'action':'review_timecode'},actions,fallback),fallback)
        self.assertNotEqual(resolution(g,actions,('timing',''),dict(status,full_scan_attempted=True),None,{},None)[0],'scan_full')
        status.update(speech_map_scope='full',cue_activity={'no_activity':1})
        g=evaluate(status,{}, {},{},None,[],None,0,1)
        self.assertEqual(resolution(g,actions,('timing',''),status,None,{},None)[0],'residual')
    def test_full_worker_route_without_mutating_cues(self):
        p=FIX/'narration.wav'; sig=source_signature(p); old=build_speech_map(SCAN,p,sig)
        ui=S(_video_recovery_context=lambda:(p,sig,'state',REF),_video_recovery_current=lambda *a:True,
             _recognition_content=lambda:'dialogue',_video_project_duration=lambda:12000,_speech_map_stamp=old,
             video_status=Mock(),video_asr_resume=Mock(),pro_timeline=Mock(),_timeline_refresh=Mock(),
             _video_autosave_session=Mock(),_video_offer_completion=Mock(),enqueue=Mock())
        box=Mock()
        run=method('_video_scan_missing_dialogue',PROJECT_DIR=FIX,QMessageBox=box,QTimer=Mock())
        original=list(REF);run(ui,full=True)
        args,kw=ui.enqueue.call_args
        self.assertEqual(args[2],[]);self.assertEqual(args[4],())
        kw['success'](SCAN)
        self.assertEqual(ui._speech_map_stamp['evidence_scope'],'full')
        self.assertEqual(REF,original);ui._video_offer_completion.assert_called_once()
        box.warning.assert_not_called()
        run(ui,full=True);ui.enqueue.call_args.kwargs['success'](dict(SCAN,local_quiet_deferred=1))
        self.assertEqual(ui._speech_map_stamp['evidence_scope'],'partial')
        self.assertTrue(ui._speech_map_stamp['full_scan_attempted'])
        run(ui);self.assertEqual(ui.enqueue.call_args.args[2],REF)

if __name__=='__main__':unittest.main()
