from vnvoice.workspace_core import preview_height, compact_navigation


def test_portrait_preview_bounded():
    assert preview_height(900, 9/16, 300) == 300


def test_landscape_preview_aspect():
    assert preview_height(640, 16/9, 500) == 360


def test_invalid_aspect():
    assert preview_height(640, float('nan'), 500) == 360


def test_minimum_preview():
    assert preview_height(100, 16/9, 80) == 180


def test_navigation_hysteresis():
    assert compact_navigation(950, False, False)
    assert compact_navigation(1020, False, True)
    assert not compact_navigation(1100, False, True)
    assert compact_navigation(1500, True, False)
