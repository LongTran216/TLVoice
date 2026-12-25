from types import SimpleNamespace as NS
from vnvoice.verified_strategy_memory import load,save_reviewed,cue_key,NAME
from vnvoice.recovery_strategy_memory import StrategyMemory

def test_reviewed_only_and_deduplicated(tmp_path):
    folder=tmp_path/('a'*64);folder.mkdir()
    c=NS(start_ms=100,end_ms=500,text='one'); d=NS(start_ms=500,end_ms=600,text='two')
    report=dict(verified_strategy_scope=folder.name,verified_strategy_candidates=[dict(id='b'*64,route='gain',target=600,gain=500,keys=[cue_key(c),cue_key(d)])])
    assert save_reviewed(tmp_path,report,[c],[c,d])==0
    assert save_reviewed(tmp_path,report,[c,d],[c])==0
    assert save_reviewed(tmp_path,report,[c,d],[c,d])==1
    assert save_reviewed(tmp_path,report,[c,d],[c,d])==0
    assert load(folder)==[dict(id='b'*64,route='gain',target=600,gain=500)]
    other=tmp_path/('c'*64);other.mkdir();(other/NAME).write_bytes((folder/NAME).read_bytes())
    assert load(other)==[]
    (folder/NAME).write_text('{}');assert load(folder)==[]

def test_history_advisory(tmp_path):
    folder=tmp_path/('a'*64);folder.mkdir()
    c=NS(start_ms=100,end_ms=200,text='one'); d=NS(start_ms=200,end_ms=700,text='two')
    report=dict(verified_strategy_scope=folder.name,verified_strategy_candidates=[dict(id='b'*64,route='a',target=500,gain=100,keys=[cue_key(c)]),dict(id='c'*64,route='b',target=500,gain=500,keys=[cue_key(d)])])
    assert save_reviewed(tmp_path,report,[c,d],[c,d])==2
    m=StrategyMemory()
    for r in load(folder):m.observe(r['route'],r['target'],r['gain'])
    assert m.preferred_index(['a','b'])==1
    assert m.preferred_index(['unknown','b'])==0

def test_worker_emits_reviewable_group_and_loads_history(tmp_path):
    from test_rc894_recovery_director import run
    from test_rc659_strategy_dashboard import source
    from test_rc356_deep_recall import Model,row
    from vnvoice.recovery_policy import DecodeBudget
    p=source(tmp_path/'a.wav'); cp=tmp_path/('d'*64)
    out=run(p,Model([[],[row(.6,1.1,'raw')]]),[(1000,1500)],DecodeBudget(2,10),cp)
    assert out.deep_report['verified_strategy_history']==0
    assert len(out.deep_report['verified_strategy_candidates'])==1
    assert save_reviewed(tmp_path,out.deep_report,out,out)==1
    m=Model([])
    replay=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert replay==out and not m.calls
    assert replay.deep_report['verified_strategy_history']==1
    assert replay.deep_report['verified_strategy_candidates']==[]
