from vnvoice.resource_forecast import ResourceHistory, GIB


def plan(n=4):
    return dict(profile='balanced', cpu_threads=n, memory_tier='16GB', memory_at_start={'available':5*GIB})


def seed(h,n,drop,times):
    h.data[h.key('job',plan(n))]=[dict(seconds=t,ram_drop=drop*GIB) for t in times]


def test_consistently_faster_safe_ceiling(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5,[8,9,10]); seed(h,3,2,[10,11,12]); seed(h,2,1,[6,7,8]); seed(h,1,1,[5,6,7])
    p,e,a=h.adapt_cpu('job',plan()); assert p['cpu_threads']==1 and not e['low_headroom']; assert a['selection_policy']=='historical_timing_margin'


def test_overlapping_times_keep_highest(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5,[8]*3); seed(h,3,2,[10,11,12]); seed(h,2,1,[5,7,9]); assert h.adapt_cpu('job',plan())[0]['cpu_threads']==3


def test_fast_but_unsafe_or_sparse_not_selected(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,5,[8]*3); seed(h,3,2,[10]*3); seed(h,2,5,[2]*3); seed(h,1,1,[1,2]); assert h.adapt_cpu('job',plan())[0]['cpu_threads']==3


def test_no_speed_downgrade_when_current_safe(tmp_path):
    h=ResourceHistory(tmp_path/'history'); seed(h,4,2,[10]*3); seed(h,1,1,[1]*3); p=plan(); assert h.adapt_cpu('job',p)[0] is p
