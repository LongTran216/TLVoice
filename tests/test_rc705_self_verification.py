import pytest
from vnvoice.production_director import StageDirector
from vnvoice.autonomous import signature


def run(d, name, p, action, validator=lambda p: None, **kw):
    d.run(name,p,action,validator,check=kw.pop('check',lambda:None),signature=signature,persist=lambda:None,report=lambda _:None,**kw)


def test_retry_only_validation(tmp_path):
    p=tmp_path/'a'; state={'completed':{}}; d=StageDirector(state,{'a':()}); calls=[]
    def action(p):
        calls.append(1); p.write_text('bad' if len(calls)==1 else 'good')
    def validate(p):
        if p.read_text()!='good': raise ValueError('bad')
    run(d,'a',p,action,validate,retry_validation=True)
    assert len(calls)==2 and state['performance']['retries']==1 and state['completed']['a']==signature(p)

@pytest.mark.parametrize('error',[RuntimeError,InterruptedError])
def test_action_errors_not_retried(tmp_path,error):
    d=StageDirector({'completed':{}},{'a':()}); calls=[]
    def action(p): calls.append(1); raise error('stop')
    with pytest.raises(error): run(d,'a',tmp_path/'a',action,retry_validation=True)
    assert len(calls)==1 and not d.verified


def test_stale_output_rejected(tmp_path):
    p=tmp_path/'a'; p.write_text('old'); state={'completed':{}}; d=StageDirector(state,{'a':()})
    with pytest.raises(ValueError,match='stale'): run(d,'a',p,lambda p:None)
    assert not state['completed']

@pytest.mark.parametrize('during',[False,True])
def test_dependency_mutation_invalidates_branch(tmp_path,during):
    a,b=tmp_path/'a',tmp_path/'b'; state={'completed':{'c':'old'}}; d=StageDirector(state,{'a':(),'b':('a',),'c':()})
    run(d,'a',a,lambda p:p.write_text('old'))
    if not during: a.write_text('modified')
    def action(p):
        p.write_text('new'); a.write_text('changed again')
    with pytest.raises(RuntimeError,match='dependency changed'): run(d,'b',b,action)
    assert state['completed']=={'c':'old'}


def test_retry_exhaustion(tmp_path):
    state={'completed':{}}; d=StageDirector(state,{'a':()}); calls=[]
    def action(p): calls.append(1); p.write_text(str(len(calls)))
    def validate(p): raise ValueError('bad')
    with pytest.raises(ValueError): run(d,'a',tmp_path/'a',action,validate,retry_validation=True)
    assert len(calls)==2 and not state['completed']


def test_transitive_dependency_change(tmp_path):
    state={'completed':{}}; d=StageDirector(state,{'a':(),'b':('a',),'c':('b',)})
    a,b,c=(tmp_path/n for n in 'abc')
    run(d,'a',a,lambda p:p.write_text('a'))
    run(d,'b',b,lambda p:p.write_text('b'))
    a.write_text('changed')
    with pytest.raises(RuntimeError,match='dependency changed'): run(d,'c',c,lambda p:pytest.fail('unexpected execution'))
    assert not state['completed']
