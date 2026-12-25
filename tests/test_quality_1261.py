from pathlib import Path
import json
import tomllib
from vnvoice import __version__
from vnvoice.quality_cli import inspect_installation, main


def test_audit_passes_on_source_tree():
    report = inspect_installation()
    assert report["ok"]
    assert report["version"] == __version__
    assert all(v == "ok" for v in report["modules"].values())


def test_audit_detects_missing_modules(tmp_path):
    report = inspect_installation(tmp_path)
    assert not report["ok"]
    assert "main" in report["errors"]


def test_audit_detects_invalid_syntax(tmp_path):
    root = Path(__file__).parents[1] / "src" / "vnvoice"
    for name in inspect_installation(root)["modules"]:
        (tmp_path / (name + ".py")).write_text("x = 1", encoding="utf-8")
    (tmp_path / "main.py").write_text("def broken(:", encoding="utf-8")
    report = inspect_installation(tmp_path)
    assert not report["ok"]
    assert report["modules"]["main"].startswith("invalid:")


def test_cli_json(capsys):
    assert main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out)["version"] == __version__


def test_release_metadata():
    root = Path(__file__).parents[1]
    assert tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"] == __version__
    main_code = (root / "src/vnvoice/main.py").read_text(encoding="utf-8")
    assert 'VNVoice Studio ' + __version__.rsplit('.', 1)[0] in main_code
