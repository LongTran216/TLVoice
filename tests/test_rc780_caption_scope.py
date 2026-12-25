import pytest
from vnvoice.frame_preview_geometry import caption_scope_rows, preview_target, project_caption_position

@pytest.mark.parametrize('scope,expected',[('current',(2,)),('selected',(1,3)),('all',(0,1,2,3))])
def test_scope(scope,expected):
    assert caption_scope_rows(2,[3,1,1,-1,4],4,scope)==expected

def test_invalid_scope():
    with pytest.raises(ValueError): caption_scope_rows(1,[],3,'other')

def test_empty_scope():
    assert caption_scope_rows(-1,[],0,'all')==()
    assert caption_scope_rows(-1,[],3,'current')==()

def test_keep_source():
    assert preview_target(None,(1920,1080))==(1920,1080)
    assert preview_target(None,(1080,1920))==(1080,1920)
    assert preview_target((720,1280),(1920,1080))==(720,1280)

def test_native_portrait_no_implicit_safe_clamp():
    assert project_caption_position(0,1080,(1080,1920),safe=False)==(0,1)
    assert project_caption_position(0,1080,(1080,1920),safe=True)!=(0,1)
