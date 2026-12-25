"""Test actual GUI method source with fake widgets plus real SQLite/batch adapters."""
import ast
import tempfile
from pathlib import Path
from types import SimpleNamespace as S
from unittest import TestCase
from unittest.mock import Mock,patch
from dataclasses import astuple
from threading import Event

from vnvoice.workflow_outcome import receipt,workflow_outcome,display_progress
from vnvoice.gui_task_queue import GuiAuditQueue
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.video_tools import Cue
from vnvoice.tts_memory import TTSMemoryPause

SOURCE=Path(__file__).resolve().parents[1]/'src/vnvoice/main.py'
def method(name):
    node=next(x for x in ast.walk(ast.parse(SOURCE.read_text(encoding='utf-8'))) if isinstance(x,ast.FunctionDef) and x.name==name)
    node.decorator_list=[]
    env=dict(__package__='vnvoice',Path=Path,QMessageBox=Mock(),QColor=Mock())
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE),'exec'),env)
    return env[name]

class Workflow(TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
    def ticket(self):
        q=GuiAuditQueue(self.root);q.append((print,(),None,None,{}));q.pop(0);return q.active_ticket

    def test_bad_receipt_rejected(self):
        for kwargs in ({'done':1,'total':0},{'total':1,'done':0},{'total':1,'done':1,'review':1}):
            with self.assertRaises(ValueError):receipt('batch','completed','reported',**kwargs)
        with self.assertRaises(ValueError):receipt('render','completed','not_applied')
        with self.assertRaises(ValueError):receipt('batch','failed','reported',reasons=['secret path'])
        bad=receipt('batch','completed','pending');bad['total']=-1
        with self.assertRaises(ValueError):workflow_outcome(bad)

    def test_actual_translation_stale(self):
        fn=method('_video_translate_done')
        u=S(video_ai_status=Mock(),_video_result_source_matches=lambda *a:False)
        status=fn(u,[],None,[(1,)],signature='old')
        self.assertEqual(status['disposition'],'not_applied')
        self.assertEqual(status['outcome'],'incomplete')
        self.assertEqual(display_progress(status),0)

    def translation_fixture(self,save=True,session_fail=False):
        c=Cue(0,1000,'hello');after=Cue(0,1000,'xin chào')
        u=Mock()
        u._video_loaded_path=None;u._video_collect_cues.return_value=[c]
        u._video_selected_row.return_value=-1
        u._auto_subtitle_export.return_value='ok.srt' if save else None
        if session_fail:u._video_autosave_session.side_effect=OSError('private')
        u.video_cues.columnCount.return_value=3
        with patch('vnvoice.translation_quality.audit_translation',return_value=[]):
            status=method('_video_translate_done')(u,[after],None,(astuple(c),),'en','vi')
        u.video_cues.item.return_value.setText.assert_called_once_with('xin chào')
        return status
    def test_translation_applied_review(self):
        s=self.translation_fixture()
        self.assertEqual((s['outcome'],s['disposition']),('needs_review','applied'))
        self.assertEqual(display_progress(s),99)
    def test_translation_export_failure(self):
        s=self.translation_fixture(save=False)
        self.assertEqual((s['outcome'],s['disposition']),('incomplete','partial'))
        self.assertIn('export_failed',s['reason_codes'])
    def test_translation_autosave_failure(self):
        s=self.translation_fixture(session_fail=True)
        self.assertIn('session_save_failed',s['reason_codes'])
        self.assertEqual(s['outcome'],'incomplete')
    def test_dubbing_stale(self):
        u=Mock()
        with patch('vnvoice.media_integrity.source_unchanged',return_value=False):
            status=method('_video_dubbing_done')(u,'x.wav','old.mp4',(),signature='old')
        self.assertEqual(status['disposition'],'not_applied')
        u.video_narration.setText.assert_not_called()
    def test_dubbing_review_missing_rows(self):
        source=self.root/'clip.mp4';source.write_bytes(b'x')
        u=Mock();u.video_source.text.return_value=str(source)
        snapshot=(Cue(0,1000,'hi'),);u._video_collect_cues.return_value=snapshot
        with patch('vnvoice.media_integrity.source_unchanged',return_value=True):
            s=method('_video_dub_review_done')(u,{'rows':[]},str(source),snapshot,'stamp')
        self.assertEqual(s['reason_codes'],['invalid_result'])
    def test_render_missing_file(self):
        u=Mock()
        s=method('_video_render_done')(u,str(self.root/'missing.mp4'))
        self.assertEqual(s['outcome'],'failed')

    def test_actual_controller_records_rejection(self):
        t=self.ticket()
        with gui_task_scope('print',self.root,ticket=t):pass
        u=Mock();u._active_task_name='translation';u._active_task_ticket=t
        status=receipt('translation','incomplete','not_applied',total=3,reasons=['stale_request'])
        method('_task_done')(u,[],lambda result:status)
        u._set_activity_state.assert_called_once_with('incomplete')
        u.progress_bar.setValue.assert_called_once_with(0)
        row=t.store.get(t.job)
        self.assertEqual((row['state'],row['progress']),('incomplete',0.))
        self.assertEqual(row['checkpoint']['publication_state'],'not_applied')
        self.assertEqual(row['checkpoint']['workflow_publication'],status)

    def test_recognition_rejected_publication(self):
        t=self.ticket()
        with gui_task_scope('print',self.root,ticket=t):pass
        t.publish('incomplete',applied=False)
        row=t.store.get(t.job)
        self.assertEqual(row['checkpoint']['publication_state'],'not_applied')
        self.assertEqual(row['progress'],0.)

    def test_engine_receipt_and_publication_bound(self):
        from vnvoice.batch_production import batch_publication
        t=self.ticket()
        pending=receipt('batch','needs_review','pending',total=3,done=3,review=1,reasons=['quality_unknown'])
        with gui_task_scope('print',self.root,ticket=t) as a:a['workflow']=pending
        with self.assertRaises(ValueError):t.publish('needs_review',receipt=pending)
        with self.assertRaises(ValueError):t.publish('needs_review',receipt=receipt('batch','needs_review','reported',total=4,done=4,review=1))
        published=batch_publication(pending)
        t.publish(published['outcome'],receipt=published)
        row=t.store.get(t.job)
        self.assertEqual(row['state'],'needs_review')
        self.assertEqual(row['checkpoint']['publication_state'],'reported')
        self.assertEqual(row['checkpoint']['workflow_outcome'],pending)

    def test_memory_pause_not_cancelled(self):
        t=self.ticket()
        with self.assertRaises(TTSMemoryPause):
            with gui_task_scope('print',self.root,ticket=t):
                raise TTSMemoryPause('Tạm dừng tạo giọng để bảo vệ RAM')
        row=t.store.get(t.job)
        self.assertEqual(row['state'],'paused')
        self.assertEqual(row['error'],'TTSMemoryPause')
        self.assertEqual(t.store.resumable(),[])

    def test_batch_mixed_real_manifest(self):
        from vnvoice.batch_production import create_batch,run_batch_report,batch_publication,inspect_batch
        from vnvoice.autonomous import Production
        source=self.root/'clip';source.write_bytes(b'data')
        bad=self.root/'missing'
        output=self.root/'out.mp4';output.write_bytes(b'output')
        queue=self.root/'batch.json'
        create_batch(queue,[Production(str(source),str(self.root),dub=False),Production(str(bad),str(self.root),dub=False)])
        result=run_batch_report(queue,runner=lambda *a,**kw:str(output))
        s=batch_publication(result)
        self.assertEqual((s['outcome'],s['total'],s['done'],s['review']),('incomplete',2,1,1))
        self.assertEqual([r['state'] for r in inspect_batch(queue)],['completed','failed'])

    def test_batch_cancelled_keeps_remaining(self):
        from vnvoice.batch_production import create_batch,run_batch_report,batch_publication
        from vnvoice.autonomous import Production
        source=self.root/'clip';source.write_bytes(b'data')
        queue=self.root/'batch.json';create_batch(queue,[Production(str(source),str(self.root),dub=False)])
        token=Event();token.set()
        runner=Mock()
        result=run_batch_report(queue,cancel=token,runner=runner)
        self.assertEqual(batch_publication(result)['outcome'],'cancelled')
        self.assertEqual(result['queued'],1)
        runner.assert_not_called()

    def test_batch_detects_overwritten_prior_output(self):
        from vnvoice.batch_production import create_batch,run_batch_report,batch_publication
        from vnvoice.autonomous import Production
        a=self.root/'a';b=self.root/'b';a.write_bytes(b'a');b.write_bytes(b'b')
        out=self.root/'out.mp4'
        queue=self.root/'queue.json'
        create_batch(queue,[Production(str(a),str(self.root),dub=False),Production(str(b),str(self.root),dub=False)])
        def runner(config,**kwargs):
            out.write_bytes(Path(config.source).read_bytes())
            return str(out)
        r=run_batch_report(queue,runner=runner)
        self.assertEqual((r['completed'],r['failed']),(1,1))
        self.assertEqual(batch_publication(r)['outcome'],'incomplete')
