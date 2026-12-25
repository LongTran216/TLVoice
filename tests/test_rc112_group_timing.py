import pytest
from vnvoice.group_timing import plan_shift
from vnvoice.dialogue_model import DialogueRecord

def rec(i,a,b): return DialogueRecord(str(i),a,b,'原文',960,970,'Nam')

def test_group():
    rows=(rec(1,100,300),rec(2,400,600),rec(3,1000,1400))
    result=plan_shift(rows,[0,1],200,1500)
    assert [(r.start_ms,r.end_ms) for r in result]==[(300,500),(600,800),(1000,1400)]
    assert result[0].uid==rows[0].uid and result[0].text==rows[0].text
    assert rows[0].start_ms==100

@pytest.mark.parametrize('selected,offset,duration,locked',[([0],-101,1500,()),([0],250,1500,()),([2],200,1500,()),([0],10,1500,(0,)),([],10,1500,()),([3],10,1500,())])
def test_reject(selected,offset,duration,locked):
    with pytest.raises(ValueError): plan_shift((rec(1,100,300),rec(2,400,600),rec(3,1000,1400)),selected,offset,duration,locked)

def test_existing_overlap_can_improve():
    rows=(rec(1,100,500),rec(2,400,600))
    assert plan_shift(rows,[0],-50)[0].start_ms==50
    with pytest.raises(ValueError): plan_shift(rows,[0],50)

def test_no_crossing():
    with pytest.raises(ValueError): plan_shift((rec(1,100,300),rec(2,400,600)),[0],600)

def test_bilingual_link(tmp_path):
    from vnvoice.cue_alignment import make_source_link, update_source_link, valid_source_link
    from dataclasses import replace
    source=tmp_path/'video.mp4'; source.write_bytes(b'source')
    rows=(rec(1,100,300),rec(2,500,700))
    before=[r.cue() for r in rows]
    original=[replace(c,text='Original '+str(i)) for i,c in enumerate(before)]
    link=make_source_link(source,before,original,'en')
    after=[r.cue() for r in plan_shift(rows,[0],50)]
    refreshed=update_source_link(link,source,before,after)
    result=valid_source_link(refreshed,source,after)
    assert result[0].text==original[0].text and result[0].start_ms==150
    assert result[1]==original[1]
