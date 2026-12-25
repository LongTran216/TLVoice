from pathlib import Path
import ast
import pytest
from vnvoice.workspace_core import wide_video_workspace

MAIN = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')

@pytest.mark.parametrize('width,previous,expected', [(1000,False,False),(1319,False,False),(1320,False,True),(1240,True,True),(1239,True,False),(1280,False,False),(1280,True,True)])
def test_workspace_hysteresis(width,previous,expected):
    assert wide_video_workspace(width,previous) is expected

def test_reparent_preserves_table_and_visibility():
    ast.parse(MAIN)
    body=MAIN.split('    def _reflow_video_workspace(self):',1)[1].split('    def _video_listen_selected',1)[0]
    assert 'split.insertWidget(0, editor)' in body
    assert 'layout.insertWidget(layout.indexOf(split)+1, editor)' in body
    assert 'editor.setVisible(visible)' in body
    assert MAIN.count('self.video_cues = QTableWidget(0, 5)')==1

def test_render_reservation_after_preflight():
    body=MAIN.split('    def _video_render(self, preview=False):',1)[1].split('    def _video_render_done',1)[0]
    assert body.index('signatures = tuple') < body.index('output = self._task_export') < body.index('self.enqueue(')

def test_queue_snapshot_cleanup():
    body=MAIN.split('    def _video_start_production(self):',1)[1].split('    def _create_media_batch',1)[0]
    assert body.index('if path.exists():') < body.index('write_ass(subtitle, snapshot)')
    assert 'snapshot.unlink(missing_ok=True)' in body

def test_selection_does_not_trigger_full_timeline_refresh():
    body=MAIN.split('    def _timeline_update_signals(self):',1)[1].split('    @Slot()',1)[0]
    assert 'itemSelectionChanged' not in body
    assert 'self.pro_timeline.set_selected(row)' in MAIN.split('    def _video_select_cue(self):',1)[1].split('    def ',1)[0]
