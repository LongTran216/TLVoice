from test_rc537_character_audit import rows, report
from test_rc529_visual_identity import setup
from vnvoice.visual_identity_review import review_identity


def test_cross_relationship_overlap_blocks_split():
    r=rows(['A','A','B','B'])
    for i,j in [(3,1),(4,2)]:
        r[i].update(start_ms=r[j]['start_ms'],end_ms=r[j]['end_ms'])
    out=report(r,['X']*4)
    assert len(out['relationships'])==2
    assert not out['split_candidates']


def test_cross_relationship_overlap_blocks_merge():
    r=rows(['A']*4)
    r[3].update(start_ms=r[1]['start_ms'],end_ms=r[1]['end_ms'])
    assert not report(r,['X','X','Y','Y'])['merged_label_candidates']


def test_touching_relationships_remain_valid():
    r=rows(['A','A','B','B'])
    r[3].update(start_ms=r[2]['end_ms'])
    assert report(r,['X']*4)['split_candidates']


def test_duplicate_verdict_abstains():
    a,v,s=setup()
    out=review_identity(a,v,s,lambda *args,**kw:{'results':[
        dict(row=1,status='proposed_for_manual_approval',identity='A'),
        dict(row=1,status='proposed_for_manual_approval',identity='B')]})
    assert out['rows'][0]['proposed_identity'] is None
    assert out['rows'][0]['acoustic_status']=='duplicate_acoustic_verdict'
