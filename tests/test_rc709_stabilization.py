import pytest
from vnvoice.autonomous import signature
from vnvoice.production_director import StageDirector


def run(d, name, path, sig=signature, action=None, persist=lambda:None):
    d.run(name, path, action or (lambda p:p.write_text(name)), lambda p:None,
          check=lambda:None, signature=sig, persist=persist, report=lambda _:None)


def test_unreadable_output_invalidates_descendants(tmp_path):
    p=tmp_path/'a'; p.write_text('old')
    state={'completed':{'a':signature(p),'b':['old'],'c':['valid']}}
    d=StageDirector(state,{'a':(), 'b':('a',), 'c':()}); writes=[]
    def locked(p): raise PermissionError('locked')
    with pytest.raises(PermissionError):
        run(d,'a',p,locked,lambda p:pytest.fail('must not run'),lambda:writes.append(dict(state['completed'])))
    assert writes==[{'c':['valid']}]
    assert d.state['performance']['stages']['a']['reason']=='output_unreadable'


def test_multiple_changed_dependencies_invalidated_before_execution(tmp_path):
    state={'completed':{}}; d=StageDirector(state,{'a':(), 'b':(), 'c':(), 'export':('a','b')})
    for n in ('a','b','c'): run(d,n,tmp_path/n)
    for n in ('a','b'): (tmp_path/n).write_text('modified')
    with pytest.raises(RuntimeError,match='a, b'):
        run(d,'export',tmp_path/'export',action=lambda p:pytest.fail('must not run'))
    assert set(state['completed'])=={'c'}
