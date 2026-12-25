from vnvoice.speaker_anchor_store import save_profile, recover_profile_draft, draft_status, profile_path
from test_rc483_acoustic_workspace import report
import json
SIG=('source',1,2,3,4)
SEL=[(1,'A'),(2,'A'),(3,'B'),(4,'B')]

def test_partial_edit(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report(); r['rows'][0]['text']='changed'
    draft,missing=recover_profile_draft(tmp_path,SIG,r)
    assert draft=={2:'A',3:'B',4:'B'} and missing==1
    assert not draft_status(r,draft)['ready']

def test_ambiguous_and_renumber(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report()
    for x in r['rows']: x['row']+=10
    r['rows'].append(dict(r['rows'][0],row=99))
    assert recover_profile_draft(tmp_path,SIG,r)==({12:'A',13:'B',14:'B'},1)

def test_corrupt_original_bank(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    p=profile_path(tmp_path,SIG); d=json.loads(p.read_text()); d['anchors'][0]['identity']='Nam'; p.write_text(json.dumps(d))
    assert recover_profile_draft(tmp_path,SIG,report())==({},0)

def test_wrong_source(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    assert recover_profile_draft(tmp_path,(*SIG[:-1],6),report())==({},0)

def test_label_difference_not_auto_renamed(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report(); r['rows'][0]['label']='C'
    draft,missing=recover_profile_draft(tmp_path,SIG,r)
    assert draft==dict(SEL) and missing==0
    assert draft_status(r,draft)=={'counts':{'A':2,'B':2},'label_differences':1,'ready':True}

def test_duplicate_current_row(tmp_path):
    save_profile(tmp_path,SIG,report(),SEL)
    r=report(); r['rows'][1]['row']=1
    assert recover_profile_draft(tmp_path,SIG,r)==({},0)
