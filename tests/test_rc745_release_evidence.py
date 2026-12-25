import json
import pytest
from test_rc177_production_acceptance import acceptance

@pytest.fixture
def matrix(tmp_path):
    rows=[]
    for scale in ('1','1.25','1.5','1.75','2'):
        name=f'scale_{scale}.json'
        rows.append({'scale':scale,'exit':0,'valid':True,'report':name})
        (tmp_path/name).write_text(json.dumps({'status':'SMOKE_PASS','qt_scale_factor':scale,'checks':[{'ok':True}]}))
    p=tmp_path/'summary.json'
    p.write_text(json.dumps({'results':rows}))
    return p

def test_valid(matrix):
    assert acceptance.verify_dpi({'status':'passed'},matrix)['status']=='passed'

@pytest.mark.parametrize('bad',[None,{},[],{'status':'SMOKE_PASS','qt_scale_factor':'2','checks':[]},{'status':'SMOKE_PASS','qt_scale_factor':'1','checks':[{'ok':True}]},{'status':'SMOKE_PASS','qt_scale_factor':'2','checks':[{'ok':False}]}])
def test_invalid_raw(matrix,bad):
    p=matrix.parent/'scale_2.json'
    if bad is None: p.unlink()
    else: p.write_text(json.dumps(bad))
    result=acceptance.verify_dpi({'status':'passed','dpi_evidence':'stale'},matrix)
    assert result['status']=='incomplete' and 'dpi_evidence' not in result

@pytest.mark.parametrize('change',[{'exit':False},{'report':'../scale_1.json'},{'valid':1}])
def test_invalid_summary(matrix,change):
    data=json.loads(matrix.read_text());data['results'][0].update(change);matrix.write_text(json.dumps(data))
    assert acceptance.verify_dpi({'status':'passed'},matrix)['status']=='incomplete'
