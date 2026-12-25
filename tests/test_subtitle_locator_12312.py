from vnvoice.subtitle_locator import union_boxes

def test_union_clamps():
    assert union_boxes([(2,3,10,9)],100,100,10)==(0,0,22,22)

def test_union_multiple():
    assert union_boxes([(20,30,5,5),(40,50,10,10)],100,100,0)==(20,30,30,30)

def test_union_empty():
    assert union_boxes([],100,100) is None

def test_union_clips():
    assert union_boxes([(95,95,20,20)],100,100,3)==(92,92,8,8)
