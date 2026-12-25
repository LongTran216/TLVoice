import json, threading
from pathlib import Path
import numpy as np
import soundfile as sf
import pytest
from vnvoice import music_long as m, native_music as n

@pytest.mark.parametrize('seconds',[15,60,61,180,181,600,3600])
def test_plan(seconds):
    lengths=m.plan(seconds)
    assert min(lengths)>=15 and max(lengths)<=60
    assert sum(lengths)-(len(lengths)-1)==seconds

def test_join(tmp_path):
    paths=[]
    for i,value in enumerate([.2,.6]):
        p=tmp_path/f'{i}.wav';sf.write(p,np.full((48000*2,2),value,dtype='float32'),48000,subtype='PCM_16');paths.append(p)
    target=tmp_path/'music.wav';m.join_audio(paths,[2,2],target,1)
    a,rate=sf.read(target);assert rate==48000 and len(a)==144000
    assert .19<a[48000,0]<.21 and .59<a[95999,0]<.61
    cancel=threading.Event();cancel.set()
    old=target.read_bytes()
    with pytest.raises(InterruptedError):m.join_audio(paths,[2,2],target,1,cancel)
    assert target.read_bytes()==old and not (tmp_path/'partial.wav').exists()

def test_resume(tmp_path,monkeypatch):
    calls=[];cancel=threading.Event()
    def fake(root,output,duration,*args,**kwargs):
        calls.append(duration)
        p=output/f'part{len(calls)}';p.mkdir();wav=p/'a.wav'
        sf.write(wav,np.full((duration*48000,2),.2,dtype='float32'),48000,subtype='PCM_16')
        report=p/'benchmark.json';report.write_text(json.dumps({'audio':str(wav)}))
        if len(calls)==1:cancel.set()
        return str(report)
    monkeypatch.setattr(n,'benchmark',fake)
    with pytest.raises(InterruptedError):m.generate(tmp_path,tmp_path/'reports',61,cancel=cancel)
    job=next((tmp_path/'reports').iterdir());assert json.loads((job/'production.json').read_text())['status']=='cancelled'
    cancel.clear();result=json.loads(Path(m.generate(tmp_path,tmp_path/'reports',61,cancel=cancel,resume=job)).read_text())
    assert result['actual_seconds']==61 and sf.info(result['audio']).frames==61*48000
    assert result['segments']==2 and len(calls)==3 # first segment cancelled before digest, so regenerate
    result=m.generate(tmp_path,tmp_path/'reports',61,resume=job);assert len(calls)==3

def test_lyrics_preserved():
    assert ' '.join(' '.join(m.split_lyrics('one\ntwo\nthree\nfour',2)).split())=='one two three four'
