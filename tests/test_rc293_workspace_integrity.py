import os
from vnvoice import timeline_media as tm, preview_cache as pc, voice_storage as vs


def replace_same_metadata(path):
    old=path.stat(); other=path.with_suffix('.new'); other.write_bytes(b'b')
    os.utime(other, ns=(old.st_atime_ns,old.st_mtime_ns)); os.replace(other,path)


def test_memory_cache_source_replacement_and_mutation(tmp_path):
    p=tmp_path/'media'; p.write_bytes(b'a'); calls=[]
    @tm._successful_cache(2, lambda r,a,k:bool(r))
    def extract(path, stamp):
        calls.append(1); return [path.read_bytes()]
    result=extract(p,1); result.clear()
    assert extract(p,1)==[b'a'] and len(calls)==1
    replace_same_metadata(p)
    assert extract(p,1)==[b'b'] and len(calls)==2


def test_disk_cache_source_replacement(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    p=tmp_path/'media'; p.write_bytes(b'a'); calls=[]
    @pc.persistent_preview('viewport-audio')
    def extract(path,stamp):
        calls.append(1); return [.1 if path.read_bytes()==b'a' else .2]
    assert extract(p,1)==extract(p,1)==[.1] and len(calls)==1
    replace_same_metadata(p)
    assert extract(p,1)==[.2] and len(calls)==2


def test_frame_cache_source_replacement(tmp_path,monkeypatch):
    p=tmp_path/'media'; p.write_bytes(b'a'); calls=[]
    def run(args):
        calls.append(1); return p.read_bytes()
    monkeypatch.setattr(tm,'_run',run)
    assert tm._viewport_frame(str(p),1,50)==tm._viewport_frame(str(p),1,50)==b'a'
    replace_same_metadata(p)
    assert tm._viewport_frame(str(p),1,50)==b'b' and len(calls)==2


def test_voice_plan_shared_reference(tmp_path,monkeypatch):
    p=tmp_path/'a.wav'; p.write_bytes(b'a'); calls=[]
    def status(path): calls.append(path); return 'ready'
    monkeypatch.setattr(vs,'voice_reference_status',status)
    rows=[dict(id=i,name=str(i),reference_path=str(p)) for i in range(100)]
    changes,*_=vs._sync_plan(tmp_path,[p],rows)
    assert calls==[str(p)] and not changes['add'] and not changes['remove']


def test_model_profile_detects_replacement(tmp_path,monkeypatch):
    from vnvoice import narration_content_cache as nc
    monkeypatch.setenv('HF_HUB_CACHE',str(tmp_path))
    monkeypatch.setattr(nc.metadata,'version',lambda _: '1')
    snapshot=tmp_path/'models--pnnbao-ump--vieneu-tts-v3-turbo'/'snapshots'/'revision'
    snapshot.mkdir(parents=True)
    p=snapshot/'vieneu_prefill.onnx'; p.write_bytes(b'a')
    (snapshot/'vieneu_decode_step.onnx').write_bytes(b'a')
    first=nc.local_model_profile(); assert first
    assert first==nc.local_model_profile()
    replace_same_metadata(p)
    assert nc.local_model_profile()!=first


def test_memory_cache_source_changes_during_extraction(tmp_path):
    p=tmp_path/'media'; p.write_bytes(b'a'); calls=[]
    @tm._successful_cache(2,lambda r,a,k:bool(r))
    def extract(path,stamp):
        calls.append(1); data=path.read_bytes()
        if len(calls)==1: replace_same_metadata(path)
        return [data]
    # A source mutation invalidates the in-flight result; never publish stale preview.
    assert extract(p,1)==[]
    assert extract(p,1)==[b'b'] and len(calls)==2
