import os
from pathlib import Path
from vnvoice import narration_content_cache as nc


def test_inventory_stat_once_and_mutation(tmp_path, monkeypatch):
    monkeypatch.setenv('HF_HUB_CACHE', str(tmp_path))
    monkeypatch.setattr(nc.metadata, 'version', lambda _: 'test')
    repo = tmp_path/'models--pnnbao-ump--vieneu-tts-v3-turbo'
    snap = repo/'snapshots'/'revision'
    snap.mkdir(parents=True)
    (repo/'refs').mkdir()
    ref = repo/'refs'/'main'; ref.write_text('revision')
    a = snap/'vieneu_prefill.onnx'; a.write_bytes(b'a')
    b = snap/'vieneu_decode_step.onnx'; b.write_bytes(b'b')
    baseline = nc.local_model_profile()
    assert baseline
    original = Path.stat
    counts = {str(p): 0 for p in (a,b,ref)}
    def counted(self,*args,**kwargs):
        if str(self) in counts and kwargs.get('follow_symlinks', True): counts[str(self)] += 1
        return original(self,*args,**kwargs)
    monkeypatch.setattr(Path,'stat',counted)
    assert nc.local_model_profile() == baseline
    # resolve() can add a stat on some Python versions; ref has no resolve call.
    assert counts[str(ref)] == 1
    assert all(counts[str(p)] <= 2 for p in (a,b))
    a.write_bytes(b'new content')
    assert nc.local_model_profile() != baseline
    b.unlink()
    assert nc.local_model_profile() is None


def test_dangling_snapshot_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv('HF_HUB_CACHE', str(tmp_path))
    monkeypatch.setattr(nc.metadata,'version',lambda _: 'test')
    snap=tmp_path/'models--pnnbao-ump--vieneu-tts-v3-turbo'/'snapshots'/'r'; snap.mkdir(parents=True)
    for name in ('vieneu_prefill.onnx','vieneu_decode_step.onnx'):
        (snap/name).write_bytes(b'a')
    assert nc.local_model_profile()
    (snap/'broken').symlink_to(tmp_path/'missing')
    assert nc.local_model_profile() is None
