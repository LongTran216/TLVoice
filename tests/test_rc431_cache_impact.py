from types import SimpleNamespace
import pytest
from vnvoice.dependency_audit import removal_impact
from vnvoice.cache_cleanup import pip_cache


def test_impact_transitive_cycle():
    report = {'packages': [{'name':n,'status':s,'required_by':r} for n,s,r in [('a','Chưa rõ',['b']),('b','Chưa rõ',['c']),('c','Bắt buộc',['a'])]]}
    result = removal_impact(report,['A'])
    assert result['affected']==['b','c'] and result['blocked']
    assert removal_impact(report,['c'])['protected']==['c']
    assert removal_impact(report,['missing'])['blocked']


def test_impact_warning_and_no_authority():
    report={'packages':[{'name':'x','status':'Chưa rõ','required_by':[]}], 'warnings':['bad metadata']}
    assert removal_impact(report,['x'])['blocked']
    report['warnings']=[]
    assert not removal_impact(report,['x'])['blocked']
    assert 'Chỉ mô phỏng' in removal_impact(report,['x'])['policy']


def test_pip_confirmation_and_args():
    calls=[]
    def runner(args, **kwargs):
        calls.append((args,kwargs));return SimpleNamespace(returncode=0,stdout='ok',stderr='')
    with pytest.raises(ValueError): pip_cache('purge',runner=runner)
    assert not calls
    assert pip_cache('info',runner=runner)=='ok'
    assert pip_cache('purge',confirmation='PURGE PIP',runner=runner)=='ok'
    assert calls[1][0][-2:]==['cache','purge'] and not calls[1][1]['shell']
    with pytest.raises(ValueError): pip_cache('uninstall',runner=runner)


def test_pip_failure():
    with pytest.raises(RuntimeError,match='missing'):
        pip_cache(runner=lambda *a,**k:SimpleNamespace(returncode=1,stdout='',stderr='missing'))
