from test_rc547_av_resolution import fixture
from vnvoice.unified_av_resolution import review_queue, independent_references, resolve

def test_independent_interval_selection():
    rows={i:dict(start_ms=a,end_ms=b) for i,(a,b) in enumerate([(0,20),(0,10),(10,20),(30,40),(40,50),(35,45)],1)}
    assert independent_references(rows,dict(row=4,reference_rows=[1,2,3,5,6,2]))==((2,0,10),(3,10,20),(5,40,50))

def test_queue_counts_and_preserves_manual_apply():
    a,b,c=fixture()
    a['rows'][2]['label']='A'; c[2].speaker='A'
    ac=b['acoustic']; ac['anchors'].append(dict(row=3,identity='A')); ac['acoustic']['valid_reference_rows'].append(3)
    b['pairs'].append(dict(rows=[2,3],labels=['B','A'],status='joint_split_candidate',voice='same',visual='same'))
    q=review_queue(a,b)
    assert q[0]['independent_count']==2
    assert q[0]['clips']==((2,2000,3600),(1,0,1600))
    assert resolve(a,b,[2],c,[],{})==[(1,'A')]
    a['rows'][2].update(start_ms=200,end_ms=1800)
    # RC1013: neither overlapping cue is a clean acoustic reference.
    assert review_queue(a,b)==[]

def test_invalid_target_has_no_queue_entry():
    a,b,c=fixture(); a['rows'][1]['end_ms']=a['rows'][1]['start_ms']
    assert review_queue(a,b)==[]
