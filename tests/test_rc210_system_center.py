from pathlib import Path
import ast
import pytest
from vnvoice.setup_catalog import SETUP_COMMANDS, powershell_command
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/'src/vnvoice/main.py').read_text()

def test_setup_catalog_existing_scripts():
    for _, script, _ in SETUP_COMMANDS:
        assert (ROOT/script).is_file()
        assert script in powershell_command(ROOT,script)

def test_setup_catalog_safe_quoting(tmp_path):
    path=tmp_path/"a'b";path.mkdir();(path/'INSTALL.bat').touch()
    assert "a''b" in powershell_command(path,'INSTALL.bat')
    assert powershell_command(path,'INSTALL_OCR.bat') is None
    with pytest.raises(ValueError): powershell_command(path,'../x.bat')

def test_single_setup_center_and_task_viewport():
    ast.parse(SOURCE)
    assert SOURCE.count('center_layout.addWidget(self.asr_model_panel)')==1
    assert 'group_layout.addWidget(self.asr_model_panel)' not in SOURCE
    assert 'music_layout.addWidget(self.music_model_panel)' in SOURCE
    assert 'center_layout.addWidget(models_group)' in SOURCE
    assert 'center_layout.addWidget(sherpa_group)' in SOURCE
    assert "self._scroll_workspace(build_page('Queue', self._tasks_tab))" in SOURCE
    assert 'self.player_panel.wave.setVisible(self.height() >= 720)' in SOURCE
    assert 'self.task_resources.setToolTip(full_details' in SOURCE
