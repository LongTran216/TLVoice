from pathlib import Path
from vnvoice.studio_palette import shell_colors
S=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()

def test_shell_has_one_explicit_outer_gutter():
    assert 'root.setContentsMargins(8, 8, 8, 8)' in S
    assert 'self.pages.setFrameShape(QFrame.NoFrame)' in S
    assert 'self.pages.setContentsMargins(0, 0, 0, 0)' in S
    assert 'scroller.setContentsMargins(0, 0, 0, 0)' in S

def test_full_width_recognition_and_tasks():
    for start,end in [('_video_ai_tab','_toggle_asr_advanced'),('_tasks_tab','_create_media_batch')]:
        part=S.split('    def '+start+'(',1)[1].split('    def '+end+'(',1)[0]
        assert 'content.setMaximumWidth' not in part
        assert 'addWidget(content, 1)' in part
        assert 'setContentsMargins(0, 0, 0, 0)' in part

def test_flat_container_chrome_for_all_themes():
    for theme in ('dark','light','creative'):
        css=shell_colors(theme)
        assert 'QStackedWidget#studioPages, QScrollArea#pageScroller { border: 0; padding: 0; margin: 0; }' in css
        assert 'border: 0; border-radius: 0; top: 0px;' in css
