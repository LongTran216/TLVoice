"""Dependency-light real regression; mocked AI transport, not model quality."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from urllib.error import URLError, HTTPError
from unittest.mock import patch
from vnvoice.character_director import Segment
from vnvoice.story_narrative_v2 import review
from vnvoice.story_scene_ai import scene_review, ContextTooLarge
from vnvoice.task_outcome import story_outcome, ResourceDeferred, ModelIntegrityError
from vnvoice.story_ai_presets import review_summary
from vnvoice.job_manager import JobStore

def rows(*parts):
    out=[];pos=0
    for t in parts:
        q=t.startswith('“');k='dialogue' if q else 'narration'
        out.append(Segment(pos,pos+len(t),t,k,'Chưa xác định' if q else 'Người kể chuyện',
                           'unknown' if q else 'rule','pending' if q else 'confirmed',k))
        pos+=len(t)
    return out

def fixture():
    r=rows('Không đợi hắn nói chuyện, ánh mắt Lưu Ngự chợt lóe lên, tiến lên một bước, nói: ','“Lý tổng quản, nghe ta.”',
           '\nLý Quý im lặng. Cô gái trừng mắt nhìn Lý Quý, nói: ','“Đi thôi.”')
    r[1].speaker='Lý Quý';r[1].method='rule';r[1].review='suggested'
    return r

def provider(e,m,p,verify=False):
    vals={1:('Lưu Ngự','name',0,'ánh mắt Lưu Ngự chợt lóe lên, tiến lên một bước, nói:'),3:('Cô gái','description',2,'Cô gái trừng mắt nhìn Lý Quý, nói:')}
    return {'results':[dict(id=i,speaker=vals[i][0],identity_type=vals[i][1],evidence=[dict(id=vals[i][2],quote=vals[i][3])]) for i in p['targets'] if i in vals and any(x['id']==vals[i][2] for x in p['context'])]}

def run(r, request=provider, engine=review, **kw):
    return engine(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=request,**kw)

class Outcomes(unittest.TestCase):
    def test_scope(self):
        r=fixture()
        out,s=run(r,selected_target_ids=[1])
        self.assertEqual((s['eligible'],s['outside_scope_targets'],s['skipped_targets'],s['remaining_targets']),(1,1,0,0))
        self.assertEqual(s['quality_control']['scope'],1)
        self.assertEqual(s['outcome'],'needs_review')
        self.assertEqual(out[3],r[3])
    def test_empty_selection(self):
        r=fixture();out,s=run(r,selected_target_ids=[],request=lambda *a,**k:self.fail('unnecessary inference'))
        self.assertEqual((s['eligible'],s['outside_scope_targets'],s['skipped_targets']),(0,2,0))
        self.assertEqual(s['outcome'],'completed');self.assertEqual(out,r)
    def test_long_target(self):
        r=rows('La Thiên nói: ','“'+'Nội dung dài. '*500+'”')
        msgs=[]
        out,s=run(r,progress=lambda *x:msgs.append(x))
        self.assertEqual(out,r)
        self.assertEqual((s['eligible'],s['oversize_targets'],s['remaining_targets']),(1,1,1))
        self.assertEqual(s['oversize_target_ids'],[1]);self.assertEqual(s['outcome'],'incomplete')
        self.assertEqual(msgs[-1],(0,1,'Chưa hoàn thành'))
    def test_mixed_long_and_short(self):
        r=rows('La Thiên nói: ','“'+'Dài. '*1200+'”','\nChương 2\nLa Thiên nói: ','“Đi.”')
        out,s=run(r,request=lambda *a,**k:{'results':[]})
        self.assertEqual((s['scope_targets'],s['completed_targets'],s['remaining_targets']),(2,1,1))
        self.assertEqual(s['outcome'],'incomplete')
    def test_abstention(self):
        r=fixture();out,s=run(r,request=lambda *a,**k:{'results':[]})
        self.assertEqual(out,r);self.assertEqual(s['outcome'],'needs_review')
        self.assertEqual(s['needs_review_targets'],2);self.assertEqual(s['unresolved_targets'],1)
        self.assertEqual(s['quality_control']['agreement_rate'],0)
    def test_confirmed_no_scope(self):
        r=fixture()
        for x in r:x.review='confirmed'
        out,s=run(r,request=lambda *a,**k:self.fail('locked'))
        self.assertEqual(out,r);self.assertEqual(s['scope_targets'],0)
    def test_transport_all_modes_and_resume(self):
        for balanced in [False,True]:
            for kind in [URLError('offline'),TimeoutError('timeout'),HTTPError('http://localhost',429,'limited',{},None),ResourceDeferred('RAM')]:
                with self.subTest(balanced=balanced,kind=type(kind).__name__),TemporaryDirectory() as t:
                    r=fixture();calls=[]
                    def failing(e,m,p,verify=False):
                        calls.append(verify)
                        if verify:raise kind
                        return provider(e,m,p,verify)
                    opts=dict(checkpoint=Path(t)/'ck.db',cache_identity='test',batch_size=1,budget=10,skip_empty_verification=balanced)
                    out,s=run(r,failing,**opts)
                    self.assertEqual(out,r);self.assertEqual(calls,[False,True]);self.assertEqual(s['outcome'],'paused')
                    self.assertEqual(s['remaining_targets'],2);self.assertEqual(s['service_deferred_targets'],2)
                    out,s=run(r,**opts)
                    self.assertEqual((s['cached_calls'],s['calls'],s['verified_agreements']),(1,3,2))
                    self.assertEqual(s['outcome'],'needs_review')
    def test_permanent_http_runtime(self):
        for exc in [HTTPError('http://localhost',400,'bad',{},None),RuntimeError('missing executable'),FileNotFoundError('model')]:
            with self.subTest(exc=exc):
                def fail(*a,**kw):raise exc
                out,s=run(fixture(),fail,batch_size=1)
                self.assertEqual(s['outcome'],'failed');self.assertEqual(s['calls'],1)
                self.assertEqual(s['remaining_targets'],2);self.assertEqual(s['service_request_failures'],0)
    def test_identity_error_not_swallowed(self):
        def fail(*a,**kw):raise ModelIntegrityError('changed')
        with self.assertRaises(ModelIntegrityError):run(fixture(),fail)
    def test_cancel_preflight(self):
        c=Event();c.set();r=fixture()
        out,s=run(r,cancel=c,request=lambda *a,**k:self.fail('cancelled inference'))
        self.assertEqual(out,r);self.assertEqual(s['outcome'],'cancelled')
        self.assertEqual(s['remaining_targets'],2)
    def test_cancel_between_phases_without_checkpoint(self):
        c=Event();r=fixture()
        def cancel_after(e,m,p,verify=False):
            c.set();return provider(e,m,p,verify)
        out,s=run(r,cancel_after,cancel=c)
        self.assertEqual(out,r);self.assertEqual(s['outcome'],'cancelled')
        self.assertEqual(s['calls'],1)
    def test_cancel_resume(self):
        c=Event();r=fixture()
        with TemporaryDirectory() as t:
            opts=dict(checkpoint=Path(t)/'c.db',cache_identity='test',batch_size=1,cancel=c)
            def cancel_after(e,m,p,verify=False):
                c.set();return provider(e,m,p,verify)
            out,s=run(r,cancel_after,**opts)
            self.assertEqual(s['outcome'],'cancelled');c.clear()
            out,s=run(r,**opts)
            self.assertEqual(s['cached_calls'],1);self.assertEqual(s['remaining_targets'],0)
    def test_budget_deep(self):
        out,s=run(fixture(),budget=0,batch_size=1)
        self.assertEqual((s['budget_deferred_targets'],s['remaining_targets']),(2,2))
        self.assertEqual(s['outcome'],'paused')
    def test_cached_resume_no_probe(self):
        r=fixture()
        with TemporaryDirectory() as t:
            opts=dict(checkpoint=Path(t)/'c.db',cache_identity='x')
            run(r,**opts)
            with patch('vnvoice.story_narrative_v2.service_status',side_effect=AssertionError('unexpected')):
                out,s=review(''.join(x.text for x in r),r,endpoint='x',model='x',budget=0,**opts)
            self.assertEqual(s['cached_calls'],2);self.assertEqual(s['remaining_targets'],0)
    def test_legacy_transport(self):
        r=rows('“Đi.”','\nLa Thiên nói. ','“Được.”')
        def fail(*a,**kw):raise TimeoutError('offline')
        out,s=run(r,fail,engine=scene_review,batch_size=1)
        self.assertEqual(s['outcome'],'paused');self.assertEqual(s['service_request_failures'],1)
        self.assertEqual(s['remaining_targets'],s['scope_targets'])
    def test_legacy_oversize(self):
        r=rows('“'+'Dài. '*1200+'”')
        out,s=run(r,engine=scene_review)
        self.assertEqual(s['outcome'],'incomplete')
        self.assertEqual(s['remaining_targets'],1)
    def test_summary_and_type(self):
        result=run(fixture(),budget=0)
        s=story_outcome(result);self.assertIsNotNone(s)
        self.assertIn('Tạm dừng',review_summary(s))
        self.assertIsNone(story_outcome(([],{'failed':True})))
    def test_probe_permanent_and_transient(self):
        from vnvoice.story_semantic import service_status
        r=fixture()
        for code,expected in [(400,'failed'),(503,'paused')]:
            with self.subTest(code=code),patch('vnvoice.story_semantic.probe_models',side_effect=HTTPError('http://localhost',code,'test',{},None)):
                self.assertEqual(service_status('x')['retryable'],code==503)
                out,s=review(''.join(x.text for x in r),r,endpoint='x',model='x',request=lambda *a,**k:self.fail('unexpected inference'))
                self.assertEqual(s['outcome'],expected);self.assertEqual(s['calls'],0)
    def test_offline_needs_review_without_model(self):
        from vnvoice.story_narrative_v2 import analyze_offline_project
        with TemporaryDirectory() as t:
            out,s=analyze_offline_project('La Thiên nói: “Đi thôi.”',Path(t)/'p.db',chapter_id='001')
            self.assertEqual(s['outcome'],'needs_review')
            self.assertEqual(s['calls'],0)
            self.assertEqual(s['remaining_targets'],0)
            self.assertEqual(''.join(x.text for x in out),'La Thiên nói: “Đi thôi.”')
    def test_no_false_unprocessed_review_count(self):
        _,s=run(fixture(),budget=0)
        self.assertEqual(s['needs_review_targets'],0)
        self.assertEqual(s['remaining_target_ids'],[1,3])
    def test_job_audit_terminal_states(self):
        with TemporaryDirectory() as t:
            store=JobStore(Path(t)/'jobs.db')
            for state in ['needs_review','incomplete']:
                j=store.create('story',{});o=store.claim(j,start=True)
                store.checkpoint(j,{},.5,owner=o)
                store.transition(j,'finalizing',owner=o);store.transition(j,state,owner=o)
                row=store.get(j)
                self.assertEqual(row['state'],state);self.assertIsNone(row['owner_pid'])
                self.assertEqual(row['progress'],.5)
                self.assertNotIn(j,[x['id'] for x in store.resumable()])
    def test_gui_runtime_records_explicit_state(self):
        from vnvoice.gui_task_runtime import gui_task_scope
        with TemporaryDirectory() as t:
            root=Path(t)
            with gui_task_scope('story',root) as audit:
                audit['story']=story_outcome(run(fixture(),budget=0))
            rec=JobStore(root/'gui_tasks.sqlite3').list()[0]
            self.assertEqual(rec['state'],'paused')
            self.assertEqual(rec['progress'],0)
            self.assertEqual(rec['checkpoint']['story_outcome']['remaining_targets'],2)

if __name__=='__main__':unittest.main()
