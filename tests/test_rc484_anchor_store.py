import pytest
from vnvoice.speaker_anchor_store import save_profile, load_profile, delete_profile, profile_path
from test_rc483_acoustic_workspace import report

SIG=('source',1,2,3,4)
SEL=[(1,'A'),(2,'A'),(3,'B'),(4,'B')]

def test_restore(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    assert load_profile(tmp_path,SIG,report())==(dict(SEL),'')

def test_source_changed(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    assert load_profile(tmp_path,(*SIG[:-1],5),report())==({},'')

def test_renumber(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report()
    for row in r['rows']: row['row']+=1
    assert load_profile(tmp_path,SIG,r)[0]=={i+1:n for i,n in SEL}

@pytest.mark.parametrize('field,value',[('text','changed'),('start_ms',2001),('end_ms',3600)])
def test_changed_sample(tmp_path,field,value):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report(); r['rows'][0][field]=value
    names,warning=load_profile(tmp_path,SIG,r)
    assert not names and warning

def test_duplicate(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report(); r['rows'].append(dict(r['rows'][0],row=5))
    assert not load_profile(tmp_path,SIG,r)[0]

def test_delete(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL); delete_profile(tmp_path,SIG)
    assert load_profile(tmp_path,SIG,report())==({},'')

def test_corrupt(tmp_path):
    profile_path(tmp_path,SIG).write_text('{')
    assert load_profile(tmp_path,SIG,report())[1]
