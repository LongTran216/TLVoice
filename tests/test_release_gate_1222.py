from pathlib import Path
from vnvoice.release_gate import check_whisper, report

def test_missing_model(tmp_path):
    info=check_whisper(tmp_path,"small")
    assert not info["ready"] and len(info["missing"]) == 3

def test_complete_model(tmp_path):
    path=tmp_path/"models"/"whisper"/"small"
    path.mkdir(parents=True)
    for f in ("model.bin","config.json","tokenizer.json"):
        (path/f).write_bytes(b"test")
    assert check_whisper(tmp_path,"small")["ready"]

def test_missing_environment_does_not_pass(tmp_path):
    result=report(tmp_path,strict=True)
    assert result["status"] == "INCOMPLETE"
    assert result["errors"]
