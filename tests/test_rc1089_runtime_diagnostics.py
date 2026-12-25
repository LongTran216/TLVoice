import json

from vnvoice import runtime_diagnostics as diag


def test_diagnostics_are_read_only_and_json_safe(monkeypatch):
    from vnvoice import resource_runtime
    monkeypatch.setattr(resource_runtime, "memory_snapshot", lambda: {
        "available": 3 * 2**30, "total": 8 * 2**30, "rss": 500 * 2**20
    })
    monkeypatch.setattr(resource_runtime, "cpu_budget", lambda snapshot=None: 2)
    monkeypatch.setattr(resource_runtime, "disk_snapshot", lambda path: {"free": 10 * 2**30})
    monkeypatch.setattr(resource_runtime, "resource_status", lambda: {
        "active_model_scopes": 0, "waiting_model_scopes": 0, "admissions": 4
    })
    report = diag.collect_runtime_diagnostics()
    assert report["schema_version"] == 1
    assert report["memory"]["available_gib"] == 3.0
    assert report["cpu_budget"] == 2
    assert report["tts"]["loaded"] in (None, False)
    json.dumps(report, ensure_ascii=False)


def test_diagnostics_write_atomically(tmp_path, monkeypatch):
    monkeypatch.setattr(diag, "collect_runtime_diagnostics", lambda: {"ok": True})
    target = tmp_path / "reports" / "runtime.json"
    assert diag.write_runtime_diagnostics(target) == target
    assert json.loads(target.read_text(encoding="utf-8")) == {"ok": True}
    assert not target.with_name(target.name + ".tmp").exists()
