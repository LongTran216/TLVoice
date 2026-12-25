"""Source and deterministic behavior checks without Qt or model weights."""
import ast,random,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
from vnvoice.video_tools import Cue
from vnvoice.speech_workspace import coverage_rows,coverage_snapshot,uncovered_ms
from vnvoice.subtitle_completion import completion_status,CompletionRun
from vnvoice.recovery_stop import balanced_attempt_complete,report_incomplete,save_stop,restore_stop
from vnvoice.completion_checkpoint import _write,recovery_key
from vnvoice.auto_recovery_ledger import restore_empty,record_empty
from vnvoice.interval_geometry import subtract
from vnvoice.media_integrity import source_signature

SRC=Path(__file__).resolve().parents[1]/'src/vnvoice'
DONE=S(recovery_attempt_complete=True)
W=[(0,1000)]
def method(name,**env):
    tree=ast.parse((SRC/'video_recovery_controller.py').read_text(encoding='utf-8'))
    n=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
    n.decorator_list=[]
    g={'__package__':'vnvoice','__name__':'vnvoice.video_recovery_controller','Path':Path,'Cue':Cue,**env}
    exec(compile(ast.Module(body=[n],type_ignores=[]),'<controller>','exec'),g)
    return g[name]

class Coverage(unittest.TestCase):
    def test_short_gaps_are_visible(self):
        x=completion_status([(0,1000)],[Cue(40,960,'speech')])
        self.assertEqual((x['stage'],x['gaps'],x['short_missing_ms'],x['raw_missing_ms']),('verify',(),80,80))
        self.assertIn('80 ms',x['message'])
    def test_dashboard_short_gap_not_hidden(self):
        from vnvoice.subtitle_completion import completion_dashboard
        x=completion_status([(0,1000)],[Cue(40,960,'speech')])
        d=completion_dashboard(x,{}, {},{}, {},{'proposed':0}, [('timing','Timing',''),('audit','Audit','')])
        self.assertIn('80 ms',d['compact_message']);self.assertEqual(d['recommended_action'],'timing')
    def test_full_and_empty_distinct(self):
        self.assertEqual(completion_status(None,[])['stage'],'scan')
        self.assertEqual(completion_status([],[])['total_ms'],0)
        self.assertEqual(completion_status(W,[Cue(0,1000,'speech')])['raw_missing_ms'],0)
    def test_placeholder_karaoke(self):
        a=Cue(0,200,'Phụ đề mới');b=Cue(200,400,'Phụ đề mới',speaker='A');c=Cue(400,600,'Phụ đề mới',karaoke=True)
        self.assertEqual(uncovered_ms(W,coverage_rows([a,b,c]),100),((0,200),(600,1000)))
    def test_overlaps_no_double_count(self):
        s=coverage_snapshot([(0,300),(200,800)],coverage_rows([Cue(100,400,'a'),Cue(200,600,'b')]),100)
        self.assertEqual((s['total_ms'],s['missing_ms'],s['raw_missing_ms']),(800,300,300))
    def test_random_exact_geometry(self):
        rng=random.Random(1077)
        for _ in range(300):
            spans=[(a:=rng.randrange(3000),a+rng.randrange(1,300)) for _ in range(20)]
            cues=[Cue(a:=rng.randrange(3000),a+rng.randrange(1,300),'x') for _ in range(14)]
            r=coverage_snapshot(spans,coverage_rows(cues),100)
            expected=subtract(spans,[(c.start_ms,c.end_ms) for c in cues],1)
            self.assertEqual(r['gaps'],tuple((a,b) for a,b in expected if b-a>=100))
            self.assertEqual(r['raw_missing_ms'],sum(b-a for a,b in expected))
    def test_bounded_no_repeat(self):
        run=CompletionRun(max_target_ms=1000)
        spans=[(0,1000),(2000,3000),(4000,5000)]
        self.assertEqual(run.plan(spans,[],5000)[0],((0,1000),))
        run.record_result(DONE)
        self.assertEqual(run.plan(spans,[],5000)[0],((2000,3000),))
        run.record_result([])
        self.assertEqual(run.renew().plan(spans,[],5000)[0],((2000,3000),))
    def test_crossing_blocks_only_intersections(self):
        run=CompletionRun();run.plan([(0,1000),(2000,3000),(4000,5000)],[],5000)
        run.record_result(DONE,unresolved=[Cue(900,2200,'x')])
        self.assertEqual(run.confirmed_attempted,[(4000,5000)])
    def test_foreign_proposal_invalidates(self):
        run=CompletionRun();run.plan(W,[],1000);run.record_result(DONE,unresolved=[Cue(1500,1800,'x')])
        self.assertEqual(run.confirmed_attempted,[])

class Scheduling(unittest.TestCase):
    def gate(self,deep):return balanced_attempt_complete('balanced',W,W,{'deferred':0},deep)
    def test_valid_attempt(self):
        self.assertTrue(self.gate({'deferred':0,'remaining':3}))
    def test_conflict_deferred(self):
        self.assertFalse(self.gate({'deferred':0,'conflict_verification':{'deferred':1}}))
    def test_conflict_runtime_error(self):
        self.assertFalse(self.gate({'deferred':0,'conflict_verification':{'deferred':0,'examples':[{'status':'decode_error'}]}}))
    def test_conflict_inconclusive_is_attempt_not_truth(self):
        self.assertTrue(self.gate({'deferred':0,'conflict_verification':{'deferred':0,'examples':[{'status':'inconclusive'}]}}))
    def test_bad_reports(self):
        for r in ({'deferred':False},{'deferred':0,'unresolved':2},{'deferred':0,'conflict_verification':{}},{'deferred':0,'conflict_verification':{'deferred':0,'examples':'bad'}}):
            self.assertTrue(report_incomplete(r))
            self.assertFalse(self.gate(r))
    def test_legacy_negative_scheduling_not_reused(self):
        with tempfile.TemporaryDirectory() as t:
            key='a'*64
            self.assertTrue(_write(t,'recovery_stop_rc816',key,{'reason':'empty'}))
            self.assertTrue(_write(t,'auto_recovery_rc816',key,{'windows':W}))
            self.assertIsNone(restore_stop(t,key));self.assertEqual(restore_empty(t,key,1000),[])
            self.assertTrue(save_stop(t,key,DONE,'empty'))
            class Result(list): recovery_attempt_complete=True
            self.assertTrue(record_empty(t,key,1000,W,Result()))
            self.assertEqual(restore_stop(t,key),'empty');self.assertEqual(restore_empty(t,key,1000),W)
    def test_partial_not_saved(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertFalse(save_stop(t,'a'*64,[], 'empty'))
            self.assertFalse(record_empty(t,'a'*64,1000,W,[]))

class Controller(unittest.TestCase):
    def test_loaded_source_identity(self):
        ui=S(pro_timeline=S(canvas=S(locked=False)),_video_result_source_matches=lambda *a:True,_subtitle_table_state=lambda:'s',_video_loaded_path='a')
        fn=method('_video_recovery_current')
        self.assertTrue(fn(ui,'a','i','s'))
        ui._video_loaded_path='b';self.assertFalse(fn(ui,'a','i','s'))
    def test_stale_request_no_action(self):
        ui=S(_video_recovery_current=lambda *a:True,video_status=Mock())
        method('_video_review_missing_regions')(ui,[], 'x','i','s',[],request_current=lambda:False)
        self.assertIn('Cấu hình',ui.video_status.setText.call_args.args[0])
    def test_scan_duration_reject(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x';p.write_bytes(b'media');sig=source_signature(p)
            ui=S(_video_recovery_context=lambda:(str(p),sig,'s',[]),video_status=Mock(),_recognition_content=lambda:'dialogue',
                 _video_recovery_current=lambda *a:True,_video_project_duration=lambda:4000,video_asr_resume=S(isChecked=lambda:False),enqueue=Mock())
            method('_video_scan_missing_dialogue',PROJECT_DIR=Path(t),QMessageBox=Mock(),QTimer=Mock())(ui)
            cb=ui.enqueue.call_args.kwargs['success']
            with self.assertRaises(ValueError):cb(dict(schema=1,sample_rate=16000,mode='gap_scan',duration_seconds=8,speech_spans=[]))
            self.assertFalse(hasattr(ui,'_speech_map_stamp'))
    def test_modal_change_does_not_commit_or_record(self):
        ui=S(_video_recovery_current=Mock(side_effect=[True,False]),video_status=Mock(),video_player=Mock(),_video_apply_missing_regions=Mock())
        dialog=Mock();dialog.exec.return_value=1;dialog.selected.return_value={0};dialog.selected_alternatives.return_value=set()
        with patch.dict(sys.modules,{'vnvoice.review_workspace_dialog':S(SubtitleReviewWorkspace=lambda *a,**kw:dialog)}):
            method('_video_review_missing_regions',QDialog=S(Accepted=1))(ui,[Cue(0,400,'xin')],'x','i','s',[])
        ui._video_apply_missing_regions.assert_not_called()
        self.assertIn('đã đổi',ui.video_status.setText.call_args.args[0])
    def test_static_route(self):
        t=ast.parse((SRC/'main.py').read_text());m=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='MainWindow')
        c=ast.parse((SRC/'video_recovery_controller.py').read_text());mix=next(n for n in c.body if isinstance(n,ast.ClassDef))
        self.assertIn('VideoRecoveryMixin',[ast.unparse(b) for b in m.bases])
        self.assertEqual(len([n for n in mix.body if isinstance(n,ast.FunctionDef)]),19)
        self.assertNotIn('_video_review_missing_regions',[n.name for n in m.body if isinstance(n,ast.FunctionDef)])
