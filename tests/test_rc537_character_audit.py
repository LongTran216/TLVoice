from collections import defaultdict
from vnvoice.character_identity_audit import audit_labels, balanced_targets
from vnvoice.visual_identity_review import review_identity
from test_rc529_visual_identity import setup


def rows(labels):
    return {i:dict(row=i,label=x,start_ms=i*2000,end_ms=i*2000+1000,locked=False) for i,x in enumerate(labels,1)}


def report(r, identities, **kw):
    return audit_labels(r, [], [dict(row=i,proposed_identity=n) for i,n in enumerate(identities,1)],
                        dict(duplicate_pcm_groups=[], valid_reference_rows=[], reference_banks_complete=True)|kw)


def test_split_and_merge_are_diagnostic():
    r=rows(['A','A','B','B','B','B'])
    out=report(r,['X','X','X','X','Y','Y'])
    assert [x['identity'] for x in out['split_candidates']]==['X']
    assert [x['label'] for x in out['merged_label_candidates']]==['B']


def test_duplicates_and_overlap_not_independent():
    r=rows(['A','A','B','B']); r[2]['start_ms']=r[1]['start_ms']
    assert not report(r,['X']*4)['split_candidates']
    r=rows(['A','A','B','B'])
    assert not report(r,['X']*4,duplicate_pcm_groups=[[1,3]])['split_candidates']


def test_unknown_and_gender_excluded():
    assert not report(rows(['A','A','Nam','Nam']),['X']*4)['split_candidates']


def test_incomplete_bank_abstains():
    out=report(rows(['A','A','B','B']),['X']*4,reference_banks_complete=False)
    assert out['status']=='reference_banks_incomplete' and not out['relationships']


def test_only_valid_anchors_count():
    r=rows(['A','A','B','B']); a=[dict(row=i,identity='X') for i in (1,2)]
    p=[dict(row=i,proposed_identity='X') for i in (3,4)]
    ac=dict(duplicate_pcm_groups=[],valid_reference_rows=[1],reference_banks_complete=True)
    assert not audit_labels(r,a,p,ac)['split_candidates']
    ac['valid_reference_rows'].append(2)
    assert audit_labels(r,a,p,ac)['split_candidates']


def test_balanced_audio_only_and_labels():
    r=rows(['A','A','A','B','A','B','C']); r[7]['locked']=True
    by=defaultdict(list,{i:[dict(status='experimental_association')] for i in (1,2,3,4)})
    assert balanced_targets(r,by,{2})==[1,5,4,6,3]


def test_unrecognized_identity_abstains():
    a,v,s=setup()
    out=review_identity(a,v,s,lambda *args,**kw:{'results':[dict(row=1,status='proposed_for_manual_approval',identity='not_in_anchors')]})
    assert out['rows'][0]['proposed_identity'] is None
    assert out['label_audit']['status']=='independence_unavailable'
