import pytest
from vnvoice.production_director import StageDirector, validate_graph
from vnvoice.autonomous import signature

@pytest.mark.parametrize('graph',[{'a':('b',)}, {'a':('a',)}, {'a':('b',),'b':('a',)}])
def test_invalid_graph(graph):
    with pytest.raises(ValueError): validate_graph(graph)

def run(d,name,p,action,validator=lambda p:None):
    d.run(name,p,action,validator,check=lambda:None,signature=signature,persist=lambda:None,report=lambda _:None)

def test_checkpoint_parent_must_be_verified(tmp_path):
    a=tmp_path/'a'; a.write_text('a'); b=tmp_path/'b'
    d=StageDirector({'completed':{'a':signature(a)}},{'a':(),'b':('a',)})
    with pytest.raises(RuntimeError): run(d,'b',b,lambda p:p.write_text('b'))
    run(d,'a',a,lambda p:pytest.fail('redundant'))
    run(d,'b',b,lambda p:p.write_text('b'))
    assert d.verified=={'a','b'}
    with pytest.raises(ValueError): run(d,'b',b,lambda p:None)

def test_mutated_during_validation_never_commits(tmp_path):
    p=tmp_path/'a'; state={'completed':{}}; d=StageDirector(state,{'a':()})
    with pytest.raises(ValueError): run(d,'a',p,lambda p:p.write_text('a'),lambda p:p.write_text('changed'))
    assert not state['completed'] and not d.verified

def test_reuse_mutation_rebuilds(tmp_path):
    p=tmp_path/'a'; p.write_text('old'); state={'completed':{'a':signature(p)}}; d=StageDirector(state,{'a':()})
    def validate(p):
        if p.read_text()=='old': p.write_text('changed')
    run(d,'a',p,lambda p:p.write_text('new'),validate)
    assert p.read_text()=='new'
    assert state['performance']['stages']['a']['reason']=='validation_failed'
