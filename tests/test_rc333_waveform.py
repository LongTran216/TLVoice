import json
import os
import shutil
import subprocess
from threading import Event
import numpy as np
import pytest
from vnvoice import timeline_media as tm
from vnvoice.task_runtime import TaskCancelled

@pytest.mark.parametrize('bins,total',[(256,12000000),(512,15000),(4096,20),(1,100)])
def test_peak_reference(bins,total):
    rng=np.random.default_rng(333)
    x=rng.integers(-32768,32768,15000,dtype=np.int16); x[0]=-32768
    expected=np.zeros(bins); actual=np.zeros(bins)
    for i,v in enumerate(x):
        b=min(bins-1,i*bins//total)
        expected[b]=max(expected[b],abs(int(v))/32768)
    index=0
    for start in range(0,len(x),4096):
        index=tm._accumulate_peaks(actual,x[start:start+4096].astype('<i2').tobytes(),index,total)
    assert index==len(x) and np.array_equal(actual,expected)

def test_viewport_cache_exact_size(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    p=tmp_path/'audio'; p.touch(); calls=[]
    monkeypatch.setattr(tm,'_stream_peaks',lambda p,s,d,b,r: calls.append(b) or [.2]*b)
    assert tm.viewport_audio(str(p),1,0,100,bins=4)==[.2]*4
    target=next((tmp_path/'cache').glob('*.json')); target.write_text('[0.2]')
    tm.viewport_audio.cache_clear()
    assert tm.viewport_audio(str(p),1,0,100,bins=4)==[.2]*4
    assert calls==[4,4]
    tm.viewport_audio.cache_clear()
    assert tm.viewport_audio(str(p),1,0,100,bins=4)==[.2]*4 and calls==[4,4]

def test_incomplete_peak_result_not_cached(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    p=tmp_path/'audio';p.touch();calls=[]
    monkeypatch.setattr(tm,'_stream_peaks',lambda *a: calls.append(1) or [.2])
    assert tm.viewport_audio(str(p),1,0,100,4)==[.2]
    assert tm.viewport_audio(str(p),1,0,100,4)==[.2]
    assert len(calls)==2 and not list((tmp_path/'cache').glob('*.json'))

def test_cancel_before_stream(tmp_path,monkeypatch):
    token=Event(); token.set()
    monkeypatch.setattr(tm.subprocess,'Popen',lambda *a,**k:pytest.fail('unexpected subprocess'))
    with pytest.raises(TaskCancelled): tm.cancellable_preview(token,tm.viewport_audio,str(tmp_path/'a'),1,0,100)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_real_truncated_waveform(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    p=tmp_path/'source.m4a'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=5','-c:a','aac','-movflags','+faststart',str(p)],check=True)
    valid=tm.audio_peaks(str(p),1,5000)
    assert len(valid)==256 and max(valid)>0
    data=p.read_bytes(); p.write_bytes(data[:len(data)//2])
    assert tm.audio_peaks(str(p),1,5000)==[]
    assert tm.viewport_audio(str(p),1,0,5000,128)==[]
    assert len(list((tmp_path/'cache').glob('*.json')))==1

@pytest.mark.skipif(os.name=='nt',reason='Windows ctime is creation time')
def test_memory_cache_in_place_edit(tmp_path,monkeypatch):
    p=tmp_path/'source'; p.write_bytes(b'a'); calls=[]
    @tm._successful_cache(2,lambda r,a,k:bool(r))
    def extract(path,stamp):
        calls.append(1);return [path.read_bytes()]
    assert extract(p,1)==[b'a']
    st=p.stat();p.write_bytes(b'b');os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    assert extract(p,1)==[b'b'] and len(calls)==2
