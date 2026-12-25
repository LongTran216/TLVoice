import ast
import logging
import os
import symtable
from pathlib import Path
from types import SimpleNamespace
import pytest

SOURCE = (Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8')

@pytest.mark.parametrize('stored,env_default,safe', [(True,True,False),(False,False,False),(True,True,True)])
def test_recognition_split_checkbox_initialization(monkeypatch, stored, env_default, safe):
    # RC568: GUI experiments are opt-in per session; legacy environment and stored settings do not activate them.
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT', str(int(env_default)))
    monkeypatch.setenv('VNVOICE_SAFE_START', str(int(safe)))
    checked = []
    fake = SimpleNamespace(_ui_settings=SimpleNamespace(value=lambda *a, **k: stored), video_split_clusters=SimpleNamespace(setChecked=checked.append))
    method = next(n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n, ast.FunctionDef) and n.name == '_video_ai_tab')
    node = next(n for n in method.body if isinstance(n,ast.Expr) and ast.unparse(n).startswith('self.video_split_clusters.setChecked('))
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<startup checkbox>','exec'), {'self':fake,'os':os,'logging':logging})
    assert checked == [False]


def test_recognition_does_not_reference_video_tab_local_helper():
    table = symtable.symtable(SOURCE,'main.py','exec')
    main = next(x for x in table.get_children() if x.get_name()=='MainWindow')
    ai = next(x for x in main.get_children() if x.get_name()=='_video_ai_tab')
    assert 'panel_open' not in ai.get_identifiers()
