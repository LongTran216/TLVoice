import json
import pytest
from test_rc177_production_acceptance import acceptance

@pytest.mark.parametrize('xml,expected', [
    ('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="ok"/></testsuite>', 'passed'),
    ('<testsuite tests="1" failures="0" errors="0" skipped="1"><testcase name="s"><skipped/></testcase></testsuite>', 'incomplete'),
    ('<testsuite tests="0" failures="0" errors="0" skipped="0"/>', 'incomplete'),
    ('<testsuite tests="2" failures="0" errors="0" skipped="0"><testcase/></testsuite>', 'incomplete'),
    ('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase><failure/></testcase></testsuite>', 'incomplete'),
    ('broken', 'incomplete'),
])
def test_junit_evidence(tmp_path, xml, expected):
    path=tmp_path/'test.xml'; path.write_text(xml)
    assert acceptance.verify_junit({'status':'passed'},path)['status']==expected

def test_missing_evidence(tmp_path):
    assert acceptance.verify_junit({'status':'passed'},tmp_path/'missing')['status']=='incomplete'
    assert acceptance.verify_dpi({'status':'passed'},tmp_path/'missing')['status']=='incomplete'

@pytest.mark.parametrize('scales,expected', [(['1','1.25','1.5','1.75','2'],'passed'),(['1','1.25','1.5','2'],'incomplete')])
def test_dpi_evidence(tmp_path, scales, expected):
    p=tmp_path/'summary.json'; p.write_text(json.dumps({'results':[{'scale':s,'exit':0,'valid':True,'report':f'scale_{s}.json'} for s in scales]}))
    for scale in scales:
        (tmp_path/f'scale_{scale}.json').write_text(json.dumps({'status':'SMOKE_PASS','qt_scale_factor':scale,'checks':[{'ok':True}]}))
    assert acceptance.verify_dpi({'status':'passed'},p)['status']==expected

def test_fingerprint(tmp_path):
    p=tmp_path/'src'; p.mkdir(); f=p/'a.py'; f.write_text('a=1')
    old=acceptance.source_fingerprint(tmp_path)
    (tmp_path/'reports').mkdir(); (tmp_path/'reports'/'x.json').write_text('{}')
    assert acceptance.source_fingerprint(tmp_path)==old
    f.write_text('a=2'); assert acceptance.source_fingerprint(tmp_path)!=old
