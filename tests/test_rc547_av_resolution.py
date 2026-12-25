from types import SimpleNamespace
import pytest
from vnvoice.unified_av_resolution import proposals, resolve, undo_changes


def fixture():
    rows=[dict(row=i+1,label=n,text='line',start_ms=i*2000,end_ms=i*2000+1600,locked=False) for i,n in enumerate(['A','B','C'])]
    report=dict(source=['video'],rows=rows)
    ac=dict(anchors=[dict(row=1,identity='A')],rows=[dict(row=2,previous_label='B',proposed_identity='A',status='label_conflict_review')],acoustic=dict(reference_banks_complete=True,duplicate_pcm_groups=[],valid_reference_rows=[1]))
    result=dict(source=['video'],acoustic=ac,pairs=[dict(rows=[1,2],labels=['A','B'],status='joint_split_candidate',voice='same',visual='same')])
    cues=[SimpleNamespace(text=r['text'],start_ms=r['start_ms'],end_ms=r['end_ms'],speaker=r['label']) for r in rows]
    return report,result,cues


def test_explicit_selection():
    a,b,c=fixture(); assert resolve(a,b,[],c,[],{})==[]
    assert resolve(a,b,[2],c,[],{})==[(1,'A')]

@pytest.mark.parametrize('case',['lock','duplicate','conflict','missing_anchor','incomplete','single_modality'])
def test_abstain(case):
    a,b,c=fixture()
    if case=='lock': a['rows'][1]['locked']=True
    elif case=='duplicate': b['acoustic']['acoustic']['duplicate_pcm_groups']=[[1,2]]
    elif case=='conflict': b['pairs'].append(dict(rows=[2,3],status='modality_conflict'))
    elif case=='missing_anchor': b['acoustic']['anchors'][0]['identity']='X'
    elif case=='incomplete': b['acoustic']['acoustic']['reference_banks_complete']=False
    else: b['pairs']=[]
    assert proposals(a,b)['results']==[]


def test_binding_and_stale():
    a,b,c=fixture()
    with pytest.raises(ValueError): resolve(a,b,[2],c,[],{'B':'voice'})
    c[1].speaker='changed'
    with pytest.raises(ValueError): resolve(a,b,[2],c,[],{})


def test_undo_guard():
    a,b,c=fixture()
    assert undo_changes(a,'after','after',[(1,'A')],[],[],{}, {})==[(1,'B')]
    for current,locked,bindings in [('stale',[],{}),('after',[1],{}),('after',[],{'A':'voice'})]:
        with pytest.raises(ValueError): undo_changes(a,'after',current,[(1,'A')],[],locked,{},bindings)
