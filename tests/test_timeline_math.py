from vnvoice.timeline_math import edit_interval

def test_move_preserves_duration():
    assert edit_interval(100,300,-200,'move',500)==(0,200)
    assert edit_interval(100,300,500,'move',500)==(300,500)

def test_trim_never_inverts():
    assert edit_interval(100,300,500,'left',500)==(299,300)
    assert edit_interval(100,300,-500,'right',500)==(100,101)

def test_snap():
    assert edit_interval(110,310,65,'move',500,100)==(200,400)
