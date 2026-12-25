from vnvoice.production_director import StageDirector
import pytest

def test_operation_metrics_and_reuse(tmp_path):
    p=tmp_path/'a'; state={'completed':{}}
    def sig(p): return p.read_text()
    kwargs=dict(check=lambda:None,signature=sig,persist=lambda:None,report=lambda _:None)
    d=StageDirector(state,{'a':()})
    d.run('a',p,lambda p:p.write_text('ok'),lambda p:None,**kwargs)
    m=state['performance']['stages']['a']['operation_metrics']
    assert m['execute']['calls']==1 and m['validate']['calls']==1
    assert all(r['seconds']>=0 for r in m.values())
    d=StageDirector(state,{'a':()})
    d.run('a',p,lambda p:pytest.fail('unexpected execution'),lambda p:None,**kwargs)
    m=state['performance']['stages']['a']['operation_metrics']
    assert 'execute' not in m and m['validate']['calls']==1

def test_ancestor_order():
    d=StageDirector({'completed':{}},{'d':('b','c'),'b':('a',),'a':(),'c':('a',),'e':()})
    assert d.ancestors['d']==('b','a','c')
    assert d.ancestors['e']==()

def test_failure_metrics(tmp_path):
    state={'completed':{}}; d=StageDirector(state,{'a':()})
    def fail(p): raise RuntimeError('failure')
    with pytest.raises(RuntimeError):
        d.run('a',tmp_path/'a',fail,lambda p:None,check=lambda:None,signature=lambda p:None,persist=lambda:None,report=lambda _:None)
    assert state['performance']['stages']['a']['operation_metrics']['execute']['errors']==1
    assert not state['completed']
