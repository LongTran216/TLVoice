"""Compatibility and fault-injection tests for shared file publication."""
import json
import os
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from vnvoice import autonomous, video_ocr, emotional_dubbing, music_long, video_session_recovery, video_tools


def writers():
    return [autonomous.atomic_json, video_ocr.atomic_json, emotional_dubbing.atomic_json, music_long.atomic_json,
            lambda p,v: video_session_recovery._atomic_write(p, json.dumps(v).encode()),
            lambda p,v: video_tools.atomic_vtt_text(p, json.dumps(v))]


@pytest.mark.parametrize('writer', writers(), ids=['production','ocr','emotion','music','session','vtt'])
def test_windows_transient_retry(tmp_path, monkeypatch, writer):
    target=tmp_path/'out.json'; real=os.replace; calls=[]
    def replace(src,dst):
        calls.append(Path(src))
        if len(calls)<3:
            exc=PermissionError('sharing violation'); exc.winerror=32; raise exc
        return real(src,dst)
    monkeypatch.setattr(os,'replace',replace); monkeypatch.setattr(time,'sleep',lambda _:None)
    writer(target, {'text':'Tiếng Việt'})
    assert len(calls)==3 and len(set(calls))==1
    assert json.loads(target.read_text(encoding='utf-8'))=={'text':'Tiếng Việt'}
    assert list(tmp_path.iterdir())==[target]


@pytest.mark.parametrize('writer', writers(), ids=['production','ocr','emotion','music','session','vtt'])
def test_permanent_failure_preserves_previous(tmp_path,monkeypatch,writer):
    target=tmp_path/'out.json'; target.write_bytes(b'old'); calls=[]
    def fail(*a): calls.append(a); raise OSError('disk failure')
    monkeypatch.setattr(os,'replace',fail)
    with pytest.raises(OSError): writer(target, {'new':True})
    assert target.read_bytes()==b'old' and len(calls)==1
    assert list(tmp_path.iterdir())==[target]


def test_music_does_not_overwrite_unrelated_temp(tmp_path):
    p=tmp_path/'music.json'; unrelated=p.with_suffix('.tmp'); unrelated.write_bytes(b'other owner')
    music_long.atomic_json(p, {'new':True})
    assert unrelated.read_bytes()==b'other owner'
    assert json.loads(p.read_text())=={'new':True}


def test_srt_replace_failure_preserves_previous(tmp_path,monkeypatch):
    p=tmp_path/'sub.srt'; p.write_bytes(b'old')
    def fail(*a): raise OSError('disk failure')
    monkeypatch.setattr(os,'replace',fail)
    with pytest.raises(OSError): video_tools.write_srt([video_tools.Cue(0,1000,'Xin chào')],p)
    assert p.read_bytes()==b'old' and list(tmp_path.iterdir())==[p]


def test_srt_bom_and_roundtrip(tmp_path):
    p=tmp_path/'new'/'sub.srt'; cues=[video_tools.Cue(0,1000,'Xin chào\n你好')]
    assert video_tools.write_srt(cues,p)==p
    assert p.read_bytes().startswith(b'\xef\xbb\xbf')
    assert video_tools.parse_srt(p.read_text(encoding='utf-8-sig'))==cues


def test_serialization_error_preserves_old(tmp_path):
    from vnvoice.atomic_storage import write_json
    p=tmp_path/'data.json'; p.write_bytes(b'old')
    with pytest.raises(ValueError): write_json(p, {'bad':float('nan')})
    assert p.read_bytes()==b'old' and list(tmp_path.iterdir())==[p]


def test_durability_failure_before_replace(tmp_path,monkeypatch):
    from vnvoice.atomic_storage import write_bytes
    p=tmp_path/'data.json'; p.write_bytes(b'old')
    def fail(*a): raise OSError('fsync failure')
    monkeypatch.setattr(os,'fsync',fail)
    with pytest.raises(OSError): write_bytes(p,b'new',durable=True)
    assert p.read_bytes()==b'old' and list(tmp_path.iterdir())==[p]


def test_retry_exhaustion(tmp_path,monkeypatch):
    from vnvoice.atomic_storage import write_bytes
    p=tmp_path/'data.json'; p.write_bytes(b'old'); calls=[]; delays=[]
    def fail(*a):
        calls.append(a); exc=PermissionError('locked'); exc.winerror=33; raise exc
    monkeypatch.setattr(os,'replace',fail); monkeypatch.setattr(time,'sleep',delays.append)
    with pytest.raises(PermissionError): write_bytes(p,b'new')
    assert len(calls)==8 and sum(delays)==pytest.approx(.56)
    assert p.read_bytes()==b'old' and list(tmp_path.iterdir())==[p]


def test_parallel_music_publication(tmp_path):
    p=tmp_path/'music.json'; values=[{'id':i,'body':str(i)*10000} for i in range(20)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda v: music_long.atomic_json(p,v),values))
    assert json.loads(p.read_text()) in values and list(tmp_path.iterdir())==[p]
