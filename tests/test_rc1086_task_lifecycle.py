"""Session-bound queue and publication transaction regression tests (no Qt/model)."""
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch
from vnvoice.gui_task_queue import GuiAuditQueue
from vnvoice.job_manager import JobStore
from vnvoice.gui_task_runtime import gui_task_scope
from vnvoice.task_dashboard import merge_task_history

class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.queue=GuiAuditQueue(self.root)
    def task(self,x=None): return x
    def enqueue(self,x='secret source text'):
        self.queue.append((self.task,(x,),None,None,{'api_key':'secret token'}))
        return self.queue._items[-1][1]
    def test_fifo_privacy(self):
        a,b=self.enqueue(),self.enqueue('b')
        self.assertEqual(len(self.queue),2)
        self.assertEqual(self.queue.pop(0)[1],('secret source text',))
        self.assertIs(self.queue.active_ticket,a)
        self.assertEqual(a.store.get(a.job)['state'],'queued')
        self.assertEqual(a.store.get(b.job)['state'],'queued')
        self.assertNotIn('secret',str(a.store.list()))
        self.assertEqual(a.store.resumable(),[])
    def test_cancel_queued(self):
        a,b=self.enqueue(),self.enqueue()
        self.queue.clear()
        self.assertEqual(len(self.queue),0)
        for t in (a,b):
            self.assertEqual(t.store.get(t.job)['state'],'cancelled')
            self.assertFalse(t.finish('failed'))
            with self.assertRaises(ValueError): t.start('task',self.root)
    def test_claim_and_stage(self):
        t=self.enqueue()
        with self.assertRaises(ValueError): t.store.claim(t.job,start=True)
        with self.assertRaises(ValueError): t.start('wrong',self.root)
        t.start('task',self.root)
        with self.assertRaises(ValueError): t.start('task',self.root)
        with self.assertRaises(ValueError): t.store.transition(t.job,'finalizing',owner=t.owner)
        t.stage('completed',{},.999)
        self.assertEqual(t.store.get(t.job)['state'],'finalizing')
        t.publish()
        row=t.store.get(t.job)
        self.assertEqual((row['state'],row['progress']),('completed',1.))
        self.assertFalse(t.finish('failed'))
    def test_gui_callback_failure(self):
        t=self.enqueue()
        with gui_task_scope('task',self.root,ticket=t): pass
        self.assertEqual(t.store.get(t.job)['state'],'finalizing')
        t.finish('failed','ValueError')
        row=t.store.get(t.job)
        self.assertEqual(row['state'],'failed')
        self.assertLess(row['progress'],1)
        self.assertEqual(row['checkpoint']['publication_state'],'not_published')
        self.assertNotIn(t.job,[x['id'] for x in t.store.resumable()])
    def test_review_outcome_not_promoted(self):
        t=self.enqueue()
        with gui_task_scope('task',self.root,ticket=t) as audit:
            audit['recognition']={'outcome':'needs_review','cue_count':2,'reason_codes':[]}
        self.assertEqual(t.store.get(t.job)['state'],'finalizing')
        with self.assertRaises(ValueError): t.publish('completed')
        t.publish('incomplete')
        self.assertEqual(t.store.get(t.job)['state'],'incomplete')
    def test_live_and_dead_owners(self):
        a,b=self.enqueue(),self.enqueue()
        b.start('task',self.root); b.stage('completed',{},.999)
        store=JobStore(a.store.path)
        self.assertEqual(store.get(a.job)['state'],'queued')
        with patch('vnvoice.job_manager.psutil.Process',side_effect=__import__('psutil').NoSuchProcess(123)):
            store.recover()
        for t in (a,b):
            row=store.get(t.job)
            self.assertEqual(row['state'],'interrupted')
            self.assertEqual(row['checkpoint']['publication_state'],'not_published')
            self.assertLess(row['progress'],1.)
        self.assertEqual(store.resumable(),[])
    def test_migration_and_legacy_resume(self):
        import sqlite3
        path=self.root/'old.sqlite3'
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE studio_jobs (id TEXT PRIMARY KEY,kind TEXT,state TEXT,payload TEXT,checkpoint TEXT DEFAULT '{}',progress REAL DEFAULT 0,attempts INTEGER DEFAULT 0,error TEXT DEFAULT '',created_at TEXT,updated_at TEXT)")
            db.execute("INSERT INTO studio_jobs(id,kind,state,payload,created_at,updated_at) VALUES('old','job','interrupted','{}','2026-01-01','2026-01-01')")
        store=JobStore(path)
        self.assertEqual(store.resumable()[0]['id'],'old')
        self.assertEqual(store.get('old')['volatile'],0)
    def test_dashboard(self):
        t=self.enqueue()
        rows=merge_task_history([dict(kind='tts',status='ok',created_at='2020-01-01',output_path='a.wav')],t.store.list())
        self.assertEqual(rows[0]['status'],'Đang chờ')
        self.assertIn('không tự chạy lại',rows[0]['output_path'])
        self.assertEqual(rows[1]['kind'],'Đầu ra · tts')
    def test_existing_fifo_controller(self):
        from test_rc2_queue import (test_direct_tasks_share_fifo,test_cancel_reset_only_on_next_start,
            test_launch_failure_does_not_lock_queue,test_result_uses_current_callback_synchronously)
        for fn in (test_direct_tasks_share_fifo,test_cancel_reset_only_on_next_start,
                   test_launch_failure_does_not_lock_queue,test_result_uses_current_callback_synchronously):
            fn()
    def test_reentrant_thread_finish(self):
        from test_rc2_queue import harness
        obj,_,pending=harness()
        obj.queue=self.queue
        t=self.enqueue()
        obj._active_task_ticket=t
        t.start('task',self.root);t.stage('completed',{},.999)
        obj._queue_active=True
        obj._success_callback=None
        def callback(*args):
            obj._on_thread_stopped()
            self.assertTrue(obj._queue_active)
            self.assertEqual(t.store.get(t.job)['state'],'finalizing')
            t.publish()
        obj._task_done=callback
        obj._on_worker_finished(None)
        self.assertFalse(obj._queue_active)
        self.assertEqual(t.store.get(t.job)['state'],'completed')
        self.assertTrue(pending)

    def test_atomic_queue_cancel(self):
        a,b=self.enqueue(),self.enqueue()
        with self.assertRaises(ValueError):
            a.store.cancel_volatile_batch([(a.job,a.owner),(b.job,'wrong')])
        self.assertEqual(a.store.get(a.job)['state'],'queued')
        self.assertEqual(b.store.get(b.job)['state'],'queued')
        self.queue.clear()
        self.assertEqual(a.store.get(a.job)['state'],'cancelled')

    def test_actual_process_exit_recovery(self):
        import subprocess,sys
        code="""from pathlib import Path
from vnvoice.gui_task_queue import GuiAuditQueue
import sys,os
q=GuiAuditQueue(Path(sys.argv[1]))
q.append((print,('private',),None,None,{}))
q.append((print,(),None,None,{}))
q.pop(0)
t=q.active_ticket
t.start('print',q.root)
t.stage('completed',{},.999)
os._exit(7)
"""
        proc=subprocess.run([sys.executable,'-c',code,str(self.root)],timeout=20)
        self.assertEqual(proc.returncode,7)
        rows=JobStore(self.root/'gui_tasks.sqlite3').list()
        self.assertEqual(len(rows),2)
        self.assertEqual({r['state'] for r in rows},{'interrupted'})
        self.assertTrue(all(r['checkpoint']['publication_state']=='not_published' for r in rows))

class StartupQueue(unittest.TestCase):
    def test_mainwindow_queue_config(self):
        import ast
        from types import SimpleNamespace
        from vnvoice.config import DATA_DIR
        path = Path(__file__).resolve().parents[1]/'src/vnvoice/main.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        window = next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MainWindow')
        init = next(n for n in window.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
        nodes = [n for n in tree.body if isinstance(n,ast.ImportFrom) and n.module=='config']
        for n in init.body:
            if isinstance(n,ast.ImportFrom) and n.module in ('gui_task_queue','config'):
                nodes.append(n)
            if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='self.queue':
                nodes.append(n)
                break
        obj = SimpleNamespace()
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),
             {'__package__':'vnvoice','self':obj})
        self.assertIsInstance(obj.queue,GuiAuditQueue)
        self.assertEqual(obj.queue.root,DATA_DIR)
