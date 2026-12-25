from vnvoice.resource_forecast import ResourceHistory, GIB
from vnvoice import gui_task_runtime as gui, resource_runtime as runtime


def plan(threads=4, available=5*GIB):
    return dict(profile='balanced', cpu_threads=threads, memory_tier='16GB',
                memory_at_start={'available':available})


def seed(h, threads, drop, count=3):
    h.data[h.key('job', plan(threads))] = [dict(seconds=4,ram_drop=drop)]*count


def test_select_highest_safe_observed_ceiling(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5*GIB); seed(h,3,5*GIB); seed(h,2,2*GIB); seed(h,1,GIB)
    p=plan(); result,forecast,audit=h.adapt_cpu('job',p)
    assert result['cpu_threads']==2 and p['cpu_threads']==4
    assert not forecast['low_headroom'] and audit['original_threads']==4


def test_no_unmeasured_downgrade(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5*GIB); seed(h,2,GIB,2)
    p=plan(); assert h.adapt_cpu('job',p)[0] is p


def test_no_downgrade_when_safe_or_unknown(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,GIB); seed(h,2,0)
    for p in (plan(),plan(available=None)):
        assert h.adapt_cpu('job',p)[2] is None


def test_no_cross_profile_or_task(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5*GIB)
    h.data[h.key('other',plan(2))]=[dict(seconds=4,ram_drop=0)]*3
    p=dict(plan(2),profile='eco'); h.data[h.key('job',p)]=[dict(seconds=4,ram_drop=0)]*3
    assert h.adapt_cpu('job',plan())[2] is None


def test_gui_applies_ceiling_and_audits(tmp_path,monkeypatch):
    import json
    h=ResourceHistory(tmp_path/'resource_history.json'); seed(h,4,5*GIB); seed(h,2,GIB)
    h.path.write_text(json.dumps({'schema':1,'tasks':h.data}))
    monkeypatch.setattr(gui,'resource_plan',plan)
    monkeypatch.setattr(runtime,'reclaim_for_forecast',lambda:False)
    reports=[]; monkeypatch.setattr(gui,'execution_report',lambda *a,**k:reports.append(k['telemetry']))
    with gui.gui_task_scope('job',tmp_path):
        assert runtime._local.cpu_ceiling==2
        with runtime.task_cpu_ceiling(8): assert runtime._local.cpu_ceiling==2
    assert getattr(runtime._local,'cpu_ceiling',None) is None
    assert reports[0]['resource_adaptation']['selected_threads']==2


def test_reclaim_before_reduction(tmp_path, monkeypatch):
    import json
    h=ResourceHistory(tmp_path/'resource_history.json'); seed(h,4,5*GIB); seed(h,2,GIB)
    h.path.write_text(json.dumps({'schema':1,'tasks':h.data}))
    samples=iter([plan(),plan(available=7*GIB)])
    monkeypatch.setattr(gui,'resource_plan',lambda:next(samples))
    calls=[]
    monkeypatch.setattr(runtime,'reclaim_for_forecast',lambda:calls.append(1) or True)
    reports=[]; monkeypatch.setattr(gui,'execution_report',lambda *a,**k:reports.append(k['telemetry']))
    with gui.gui_task_scope('job',tmp_path):
        assert runtime._local.cpu_ceiling==4
    assert calls==[1] and 'resource_adaptation' not in reports[0]
