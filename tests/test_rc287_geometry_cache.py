from vnvoice.production_caption import vertical_plan, _cached_vertical_plan
from test_rc280_typography_presets import P,S


def test_geometry_cache_ignores_colors_and_preserves_spacing():
    _cached_vertical_plan.cache_clear()
    text='Công cha như núi Thái Sơn'
    a=vertical_plan(text,P,S)
    assert vertical_plan(text,P.copy(),S|{'color':'#FFFF00'}) is a
    assert vertical_plan(text,P|{'vertical_row_gap':-40},S).height < a.height
    assert vertical_plan(text,P,S|{'font_size':80}) != a
    assert _cached_vertical_plan.cache_info().hits == 1


def test_geometry_cache_bounded():
    _cached_vertical_plan.cache_clear()
    for i in range(300): vertical_plan(str(i),P,S)
    assert _cached_vertical_plan.cache_info().currsize==256
    before=_cached_vertical_plan.cache_info()
    vertical_plan('a'*4097,P,S)
    assert _cached_vertical_plan.cache_info()==before
