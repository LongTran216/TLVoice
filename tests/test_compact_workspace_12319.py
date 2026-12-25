from pathlib import Path
import tomllib

SOURCE = Path(__file__).resolve().parents[1] / "src" / "vnvoice" / "main.py"

def test_preview_does_not_expand_into_blank_space():
    source = SOURCE.read_text(encoding="utf-8")
    assert "pv.addWidget(self.remove_preview, 0)" in source
    assert "preview.update()" in source
    assert "main.setMaximumHeight(545)" not in source
    assert "root.addWidget(main, 1)" in source

def test_no_frame_driven_fixed_height():
    source = SOURCE.read_text(encoding="utf-8")
    assert "self.remove_preview.setFixedHeight(" not in source
    assert "preview.setFixedHeight(target)" not in source

def test_dependency_declared():
    project = (SOURCE.parents[2] / "pyproject.toml").read_text(encoding="utf-8")
    assert any(x.startswith("faster-whisper") for x in tomllib.loads(project)["project"]["optional-dependencies"]["subtitle_offline"])
