from pathlib import Path
import ast
import pytest
from vnvoice.overlay_geometry import normalized_position

SOURCE=((Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8') + (Path(__file__).resolve().parents[1]/'src/vnvoice/main_widgets.py').read_text(encoding='utf-8'))
VIDEO=SOURCE.split('    def _video_tab(self):',1)[1].split('    def _video_listen_selected',1)[0]

@pytest.mark.parametrize('height',[1080, 1920, 3413.333, 800])
def test_scene_coordinate_roundtrip(height):
    for x,y in [(0,0),(960,540),(1920,1080),(250,970)]:
        assert normalized_position(x,y*height/1080,height)==(x,y)

def test_scene_clamps():
    assert normalized_position(-15,900,800)==(0,1080)
    with pytest.raises(ValueError): normalized_position(0,0,0)

def test_single_owner_of_style_and_audio_controls():
    ast.parse(SOURCE)
    assert 'workflow_button = QToolButton' not in VIDEO
    assert 'settings_button = QToolButton' not in VIDEO
    assert 'project_bar.addWidget(export_button)' not in VIDEO
    assert "inspector_tabs.addTab(subtitle_scroll, 'Kiểu chữ')" in VIDEO
    assert 'subtitle_layout.addWidget(self._subtitle_columns)' in VIDEO
    assert 'audio_options.addRow(regenerate)' not in VIDEO
    assert "('Tạo lại giọng', self._video_regenerate_selected_dub" in VIDEO
    assert 'speaker_layout.addWidget(cast_panel)' in SOURCE
    assert 'speaker_button = QPushButton' not in VIDEO and 'emotion_button' not in VIDEO
    assert 'menu.addAction(\'Kiểm tra thời lượng TTS thực tế' not in VIDEO
    assert 'self._audio_columns = _WorkspaceColumns(audio_basic, dub_group, compact=True)' in VIDEO

def test_drag_only_commits_at_release():
    overlay=SOURCE.split('class VideoSubtitleOverlay',1)[1].split('class VideoOverlayView',1)[0]
    assert overlay.count('self.moved(')==1
    assert 'self.moved(' in overlay.split('def mouseReleaseEvent',1)[1]
    assert 'self.video_overlay.dragging: return' in SOURCE
    assert 'normalized_position(x, y, scene_height)' in SOURCE
    assert "self.video_karaoke_effect.currentData(), caption_color(self.video_outline_color.text(), '#000000')," in SOURCE
    assert "outline_color=caption_color(self.video_outline_color.text(), '#000000')" in SOURCE
