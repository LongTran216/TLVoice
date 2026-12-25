from pathlib import Path
from vnvoice.caption_workspace import caption_color, static_caption_key


def test_color_format_matches_ass():
    assert caption_color(' #aabbcc ', '#FFFFFF') == '#AABBCC'
    for value in ('red', '#abc', '#00112233', '', '#GGGGGG'):
        assert caption_color(value, '#FFD700') == '#FFD700'


def key(**changes):
    params = dict(text='hello', x=960, y=970, font_key='Arial', colors=('#FFFFFF',), outline=3, shadow=1, surface='none', scene=(0,0,1920,1080), progress=None, scale=1.0, opacity=1.0)
    return static_caption_key(**(params | changes))


def test_static_key_changes_with_geometry_and_style():
    assert key() == key()
    for changes in ({'x': 50}, {'scene': (0,0,1920,800)}, {'text': ''}, {'font_key':'Other'}, {'colors':('#000000',)}, {'surface':'neon'}):
        assert key(**changes) != key()


def test_animation_never_reuses_static_key():
    assert key(progress=0.0) is None
    assert key(scale=0.9) is None
    assert key(opacity=0.5) is None


def test_preview_and_export_wiring():
    source = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'self._static_caption_key = key' in source
    assert 'self.dragging = True\n            self._static_caption_key = None' in source
    assert 'effects_layout.setRowVisible(surface_color_row' in source
    assert 'effects_layout.setRowVisible(self.video_motion_strength' in source
    assert source.count("caption_color(self.video_color.text(), '#FFFFFF')") == 2
