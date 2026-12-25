import ast,json,tempfile,threading,unittest,wave
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
from vnvoice.video_tools import Cue
from vnvoice.recognition_outcome import classify,guarded_recognition,recognition_outcome
from vnvoice.recognition_rescan_cache import scan_cached
from vnvoice.recognition_recovery_state import gap_aggregate_scope
from vnvoice.recognition_workspace import run_profiled
from vnvoice.recognition_publication import recognition_transaction,PublicationRollbackError
import vnvoice.recognition_rescan_cache as cache

ROOT=Path(__file__).resolve().parents[1]

def wav(path, value=1000):
    import struct
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(struct.pack('<h',value)*16000*4)

def scan_fixture(path,cues,*,exclude_spans,cancel=None):
    from vnvoice.dialogue_recovery import scan_gaps_pcm
    import numpy as np
    def gate(x,t):return [(0,len(x))] if np.any(x) else []
    return scan_gaps_pcm(path,cues,exclude_spans=exclude_spans,gate=gate,cancel=cancel)

class Cache(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name);self.p=self.root/'pcm.wav';wav(self.p)
        self.scan=Mock(side_effect=scan_fixture)
        self.identity=patch.object(cache,'runtime_identity',return_value=['fake-runtime-v1']);self.identity.start();self.addCleanup(self.identity.stop)
    def runscan(self,cues=(),excluded=(),**kw):
        return scan_cached(self.scan,self.p,cues,excluded,checkpoint_dir=self.root/'cache',**kw)
    def test_warm_exact(self):
        first={};second={}
        a=self.runscan(telemetry=first);b=self.runscan(telemetry=second)
        self.assertEqual(a,b);self.assertEqual(self.scan.call_count,1)
        self.assertEqual(second['status'],'hit');self.assertEqual(second['avoided_vad_calls'],a['vad_calls'])
    def test_geometry_changes(self):
        self.runscan([Cue(0,1000,'old')]);self.runscan([Cue(0,1000,'new')])
        self.assertEqual(self.scan.call_count,1)
        self.runscan([Cue(0,1200,'new')]);self.assertEqual(self.scan.call_count,2)
    def test_excluded_changes(self):
        self.runscan(excluded=[(0,16000)]);self.runscan(excluded=[(0,32000)])
        self.assertEqual(self.scan.call_count,2)
    def test_pcm_changes(self):
        self.runscan();wav(self.p,2000);self.runscan()
        self.assertEqual(self.scan.call_count,2)
    def test_runtime_changes(self):
        self.runscan()
        with patch.object(cache,'runtime_identity',return_value=['different']):self.runscan()
        self.assertEqual(self.scan.call_count,2)
    def test_damaged_cache(self):
        self.runscan();next(self.root.rglob('evidence.json')).write_text('{}');self.runscan()
        self.assertEqual(self.scan.call_count,2)
    def test_incomplete_not_cached(self):
        def incomplete(*a,**kw):
            result=scan_fixture(*a,**kw);result['local_quiet_deferred']=1;return result
        self.scan.side_effect=incomplete;self.runscan();self.runscan()
        self.assertEqual(self.scan.call_count,2);self.assertFalse(list(self.root.rglob('evidence.json')))
    def test_cancelled_not_cached(self):
        e=threading.Event()
        def interrupted(*a,**kw):
            r=scan_fixture(*a,**kw);e.set();return r
        self.scan.side_effect=interrupted
        with self.assertRaises(InterruptedError):self.runscan(cancel=e)
        self.assertFalse(list(self.root.rglob('evidence.json')))
    def test_cancelled_hit(self):
        self.runscan();e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):self.runscan(cancel=e)
        self.assertEqual(self.scan.call_count,1)
    def test_unknown_runtime_bypass(self):
        with patch.object(cache,'runtime_identity',return_value=None):self.runscan();self.runscan()
        self.assertEqual(self.scan.call_count,2)
    def test_symlink_bypass(self):
        (self.root/'outside').mkdir();(self.root/'cache').symlink_to(self.root/'outside',target_is_directory=True)
        self.runscan();self.runscan();self.assertFalse(list((self.root/'outside').rglob('evidence.json')))

class Outcome(unittest.TestCase):
    def test_no_cues(self):
        self.assertEqual(classify([],{} )['outcome'],'incomplete')
    def test_uncovered(self):
        self.assertEqual(classify([1],{'uncovered':[(1,2)]})['outcome'],'incomplete')
    def test_deferred(self):
        self.assertEqual(classify([1],{'recognition_performance':{'gap_recovery':{'deferred':2}}})['outcome'],'paused')
    def test_review_required(self):
        self.assertEqual(classify([1],{})['outcome'],'needs_review')
    def test_rescan_failed(self):
        self.assertEqual(classify([1],{'gap_scan':{'status':'failed'}})['outcome'],'incomplete')
    def test_bad_metrics_no_crash(self):
        self.assertEqual(classify([1],{'recognition_performance':['bad']})['outcome'],'needs_review')
    def test_guard_rejects_source_mutation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'a')
            @guarded_recognition
            def fn(video_path,cancel=None,return_words=False,coverage_out=None):
                Path(video_path).write_bytes(b'changed');return [Cue(0,100,'x')]
            with self.assertRaises(RuntimeError):fn(p)
    def test_guard_cancel_after_worker(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'a');e=threading.Event()
            @guarded_recognition
            def fn(video_path,cancel=None,return_words=False):
                cancel.set();return []
            with self.assertRaises(InterruptedError):fn(p,cancel=e)
    def test_guard_preserves_list_and_words(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'a');c={}
            @guarded_recognition
            def fn(video_path,cancel=None,return_words=False,coverage_out=None):return [Cue(0,100,'x')]
            r=fn(p,coverage_out=c);self.assertEqual(len(r),1);self.assertIsInstance(r,list)
            self.assertEqual(recognition_outcome(r),c['recognition_outcome'])
            self.assertIsNone(recognition_outcome(fn(p,return_words=True)))
    def test_profile_status(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'a')
            @guarded_recognition
            def fn(video_path,cancel=None,return_words=False,coverage_out=None,progress=None):return []
            run_profiled(fn,(p,),{},t)
            self.assertEqual(json.loads(next(Path(t).glob('*.json')).read_text())['status'],'incomplete')
    def test_aggregate_scope(self):
        a=gap_aggregate_scope('policy',[(0,10)],None)
        self.assertNotEqual(a,gap_aggregate_scope('policy',[(0,20)],{'status':'completed'}))
        self.assertEqual(a,gap_aggregate_scope('policy',[(0,10)],{'status':'completed'}))
        self.assertIsNone(gap_aggregate_scope('policy',[(0,10)],{'status':'failed'}))
        self.assertIsNone(gap_aggregate_scope('policy',[(0,10)],{'local_quiet_deferred':1}))

class Publication(unittest.TestCase):
    def test_rolls_back_evidence_first(self):
        u=S(_speech_map_stamp='old',_pre_dub_audit_stamp='stamp',_editor_snapshot=lambda:'table')
        def restore(snapshot):
            self.assertEqual(snapshot,'table');self.assertEqual(u._speech_map_stamp,'old');self.assertFalse(hasattr(u,'_shared_alignment_evidence'))
        u._editor_restore=Mock(side_effect=restore)
        with self.assertRaises(ValueError):
            with recognition_transaction(u):
                u._speech_map_stamp='new';u._shared_alignment_evidence='new';raise ValueError()
        u._editor_restore.assert_called_once()
    def test_rollback_failure_distinct(self):
        u=S(_editor_snapshot=lambda:'snapshot',_editor_restore=Mock(side_effect=RuntimeError()))
        with self.assertRaises(PublicationRollbackError):
            with recognition_transaction(u):raise ValueError()
    def test_commit_not_rollback(self):
        u=S(_editor_snapshot=lambda:'snapshot',_editor_restore=Mock())
        with recognition_transaction(u):u._speech_map_stamp='new'
        self.assertEqual(u._speech_map_stamp,'new');u._editor_restore.assert_not_called()
    def test_actual_callback_rejects_stale(self):
        p=ROOT/'src/vnvoice/main.py';tree=ast.parse(p.read_text());n=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='_video_recognize_done')
        env=dict(__package__='vnvoice');exec(compile(ast.Module(body=[n],type_ignores=[]),'<main>','exec'),env)
        u=S(video_ai_status=Mock())
        r=env[n.name](u,[],request_current=lambda:False)
        self.assertFalse(r['published']);self.assertEqual(r['outcome'],'incomplete')

    def test_historical_completion_callback(self):
        import test_rc325_recognition_report as historical
        with patch('vnvoice.subtitle_quality.asr_review',return_value=[(1,'warning','Kiểm tra câu')]):
            class Fixture:
                def setattr(self,*a):pass
            historical.test_completion_callback_updates_both_labels_and_keeps_review(Fixture())
    def test_recognition_gui_audit(self):
        from vnvoice.gui_task_runtime import gui_task_scope
        from vnvoice.job_manager import JobStore
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            with gui_task_scope('ASR synthetic',root) as data:
                data['recognition']=classify([1],{'recognition_performance':{'gap_recovery':{'deferred':1}}})
            import sqlite3
            with sqlite3.connect(root/'gui_tasks.sqlite3') as con:
                row=con.execute('select state,checkpoint from studio_jobs').fetchone()
            self.assertEqual(row[0],'paused')
            self.assertEqual(json.loads(row[1])['recognition_outcome']['cue_count'],1)
