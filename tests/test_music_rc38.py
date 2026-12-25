import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice import music_runtime as m

@pytest.fixture
def root(tmp_path):
    (tmp_path/'acestep').mkdir()
    (tmp_path/'pyproject.toml').write_text('[project]\nname="ace"\nrequires-python=">=3.11"\ndependencies=["soundfile>=0.12"]\n')
    return tmp_path

def test_metadata_gate(root,monkeypatch):
    monkeypatch.setattr(m.metadata,'version',lambda _: '0.13')
    monkeypatch.setitem(sys.modules,'torch',SimpleNamespace(version=SimpleNamespace(cuda=None,hip=None)))
    assert m.compatibility(root)['compatible_metadata']
    monkeypatch.setattr(m.metadata,'version',lambda _: '0.10')
    assert not m.compatibility(root)['compatible_metadata']
    with pytest.raises(RuntimeError):m.benchmark(root,root/'out')
    assert not (root/'out').exists()

def test_cuda_block(root,monkeypatch):
    monkeypatch.setattr(m.metadata,'version',lambda _: '0.13')
    monkeypatch.setitem(sys.modules,'torch',SimpleNamespace(version=SimpleNamespace(cuda='12.8')))
    assert not m.compatibility(root)['compatible_metadata']

def test_missing_source(tmp_path):
    with pytest.raises(ValueError):m.compatibility(tmp_path)

def test_ui_wiring():
    s=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert "section('create','Tạo nhạc AI',self._music_tab(),True)" in s
    assert "('Hàng đợi', self._scroll_workspace(build_page('Queue', self._tasks_tab))), ('Dự án & lịch sử', self._scroll_workspace(build_page('Projects', self._projects_tab)))" in s
    assert 'swatches[k].setStyleSheet' in s and 'edit.textChanged.connect(validate)' in s

def test_fetch_source(tmp_path,monkeypatch):
    import zipfile
    from vnvoice import asr_setup
    def fake(url,part):
        with zipfile.ZipFile(part,'w') as z:
            z.writestr('ACE-main/acestep/__init__.py','')
            z.writestr('ACE-main/pyproject.toml','[project]\nname="ace"')
    monkeypatch.setattr(asr_setup,'download',fake)
    target=tmp_path/'ace'
    assert m.fetch_source(target)==target
    assert (target/'VNVOICE_SOURCE_SHA256.txt').is_file()
    assert m.fetch_source(target)==target

def test_fetch_rejects_traversal(tmp_path,monkeypatch):
    import zipfile
    from vnvoice import asr_setup
    def fake(url,part):
        with zipfile.ZipFile(part,'w') as z:z.writestr('ACE-main/../outside','bad')
    monkeypatch.setattr(asr_setup,'download',fake)
    with pytest.raises(ValueError):m.fetch_source(tmp_path/'ace')
    assert not (tmp_path/'ace').exists()
