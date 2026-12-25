import pytest
from vnvoice.unified_av_review import combine
from vnvoice.unified_av_resolution import proposals, review_queue, resolve
from vnvoice.character_identity_audit import audit_labels
from vnvoice.speaker_evidence_guard import independent_rows
from test_rc547_av_resolution import fixture as correction
from test_rc540_unified_review import fixture as joint
from test_rc537_character_audit import rows, report


def test_conflicting_anchor_cannot_propagate():
    a,b,c=correction()
    b['pairs'].append(dict(rows=[1,3],status='modality_conflict'))
    assert proposals(a,b)['results']==[] and review_queue(a,b)==[]
    with pytest.raises(ValueError): resolve(a,b,[2],c,[],{})


def test_unrelated_conflict_does_not_block_clean_anchor():
    a,b,c=correction()
    a['rows'].extend([dict(row=4,label='D',text='line',start_ms=6000,end_ms=7600,locked=False)])
    b['pairs'].append(dict(rows=[3,4],status='modality_conflict'))
    assert proposals(a,b)['results'][0]['reference_rows']==[1]


@pytest.mark.parametrize('row',[1,2])
def test_third_cue_overlap_blocks_correction(row):
    a,b,c=correction(); r=a['rows'][row-1]
    a['rows'][2].update(start_ms=r['start_ms']+1,end_ms=r['end_ms']-1)
    assert proposals(a,b)['results']==[]


@pytest.mark.parametrize('kind',['duplicate_anchor','duplicate_target','stale_anchor','generic_anchor','third_overlap','invalid_time','reserved_override'])
def test_invalid_evidence_abstains_in_combine(kind):
    a,ac,f=joint()
    if kind=='duplicate_anchor': ac['anchors'].append(dict(row=1,identity='Y'))
    elif kind=='duplicate_target':
        ac['anchors']=ac['anchors'][:1]
        ac['rows']=[dict(row=2,proposed_identity='X',status='label_conflict_review',visual_links=[])]*2
    elif kind=='stale_anchor': ac['anchors'][0]['text']='stale'
    elif kind=='generic_anchor': ac['anchors'][0]['identity']='Nam (ước lượng)'
    elif kind=='third_overlap': a['rows'].append(dict(row=3,label='C',start_ms=a['rows'][0]['start_ms']+1,end_ms=a['rows'][0]['end_ms']-1,locked=False))
    elif kind=='invalid_time': a['rows'][0]['start_ms']=-1
    elif kind=='reserved_override':
        ac['anchors'][0]['identity']='Y'
        ac['rows']=[dict(row=1,proposed_identity='X',status='label_conflict_review',visual_links=[])]
        assert combine(a,ac,f)['pairs'][0]['voice']=='different'; return
    assert combine(a,ac,f)['pairs'][0]['voice']=='unknown'


def test_duplicate_audio_rows_rejected():
    a,ac,f=joint();a['rows'].append(dict(a['rows'][0]))
    with pytest.raises(ValueError): combine(a,ac,f)


def test_audit_excludes_generic_casting_label():
    r=rows(['A','A','Nam (ước lượng)','Nam (ước lượng)'])
    assert not report(r,['X']*4)['split_candidates']


def test_audit_duplicate_targets_abstain():
    r=rows(['A','A','B','B'])
    p=[dict(row=i,proposed_identity='X') for i in r]+[dict(row=1,proposed_identity='Y')]
    ac=dict(duplicate_pcm_groups=[],valid_reference_rows=[],reference_banks_complete=True)
    assert not audit_labels(r,[],p,ac)['split_candidates']


def test_nested_overlap_and_touching():
    r={i:dict(start_ms=a,end_ms=b) for i,(a,b) in enumerate([(0,100),(10,20),(30,40),(100,120),(120,130),(135,135)])}
    assert independent_rows(r)=={3,4}
