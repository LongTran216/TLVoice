from types import SimpleNamespace
import pytest
from test_rc482_acoustic_fusion import fixture
from vnvoice.speaker_acoustic_fusion import propose
from vnvoice.speaker_correction import approved_changes


def inputs():
    report,review,anchors,read,extract=fixture()
    for r in report['rows']:r['label']='C'
    report['rows'][4]['group']='other'
    out=propose(report,{'reviewed_source':[],'suggestions':[]},anchors,read,extract,selected_rows=[5])
    cues=[SimpleNamespace(text=r['text'],start_ms=r['start_ms'],end_ms=r['end_ms'],speaker=r['label']) for r in report['rows']]
    return report,out,cues

def test_selected_known():
    r,o,c=inputs(); assert approved_changes(r,o,[5],c,[],{})==[(4,'A')]

def test_no_selection():
    r,o,c=inputs(); assert approved_changes(r,o,[],c,[],{})==[]

@pytest.mark.parametrize('change',['lock','text','label','time','binding','status','old'])
def test_reject(change):
    r,o,c=inputs(); locks=[]; bindings={}
    if change=='lock':locks=[4]
    if change=='text':c[4].text='changed'
    if change=='label':c[4].speaker='D'
    if change=='time':c[4].start_ms+=1
    if change=='binding':bindings={'C':'voice'}
    if change=='status':o['results'][0]['status']='ambiguous'
    if change=='old':o['results'][0]['previous_label']='D'
    with pytest.raises(ValueError):approved_changes(r,o,[5],c,locks,bindings)

def test_locked_selected():
    r,rev,a,read,extract=fixture();r['rows'][4]['locked']=True
    assert propose(r,rev,a,read,extract,selected_rows=[5])['calls']==0
