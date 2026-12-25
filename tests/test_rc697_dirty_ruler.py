import random
from vnvoice.timeline_math import ruler_ticks, ruler_dirty_ticks

def test_dirty_ruler_preserves_all_visible_ticks_and_labels():
    rng=random.Random(697)
    for _ in range(5000):
        duration=rng.randint(100,10000000)
        zoom=rng.uniform(1,100)
        width=rng.randint(10,3000)
        offset=rng.uniform(0,duration)
        scale=max(1,width-2)*zoom/duration
        ticks,step=ruler_ticks(duration,zoom,width,offset)
        left=rng.randint(184,184+width)
        right=left+rng.randint(0,100)
        label=rng.randint(20,150)
        actual=set(ruler_dirty_ticks(ticks,offset,scale,184,left,right,label))
        expected={t for t in ticks if int(184+(t-offset)*scale)<=right+1 and int(184+(t-offset)*scale)+label+3>=left}
        assert expected<=actual
        assert actual<=set(ticks)

def test_ruler_slice_reduces_work():
    ticks=range(0,10000,100)
    assert len(ruler_dirty_ticks(ticks,0,1,184,500,508,80))<len(ticks)
    assert not ruler_dirty_ticks(ticks,0,1,184,0,100,80)
