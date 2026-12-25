from pathlib import Path


def test_clean_workspace_removes_duplicate_ribbon():
    code = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert 'workflow_layout.addWidget' not in code
    assert "'overviewCard'" not in code
    assert 'Gợi ý phần cứng: Windows x64' not in code


def test_workspace_restores_last_page_and_geometry():
    code = (Path(__file__).parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert "settings.setValue('window_geometry'" in code
    assert "settings.setValue('last_section'" in code
    assert 'self.restoreGeometry(geometry)' in code
