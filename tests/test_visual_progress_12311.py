from vnvoice.visual_inspector import sample_times

def test_sample_times_count_and_order():
    points=sample_times(215,10)
    assert len(points)==10
    assert all(a<b for a,b in zip(points,points[1:]))
    assert 0<points[0]<points[-1]<215

def test_sample_times_invalid():
    import pytest
    with pytest.raises(ValueError):sample_times(100,31)
