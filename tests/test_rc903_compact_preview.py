from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_rc879_workspace_state import method,SRC

def test_no_separate_preview_menu():
    code=SRC.read_text()
    assert 'preview_menu' not in code and 'preview_more' not in code
    assert "preview_controls.setObjectName('videoFloatingControls')" in code
    assert "basic.addRow(layout_row)" in code
    assert 'preview_transport_style' in code

def test_fullscreen_exit_works_even_if_preview_unavailable():
    o=NS(_fullscreen_dialog=Mock(),preview_available=lambda:False)
    method('fullscreen_preview')(o)
    o._fullscreen_dialog.accept.assert_called_once()
