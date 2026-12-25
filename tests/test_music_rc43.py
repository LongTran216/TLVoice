import pytest, wave, math, struct
from vnvoice.native_music import memory_policy
from vnvoice.music_post import waveform, edit_music, draft_lyrics
from vnvoice.audio_tools import ffmpeg_available, audio_duration

def test_memory_policy():
    g=1024**3
    assert memory_policy(180)==(8*g,g//2)
    assert memory_policy(180,low_memory=True)==(4*g,g)
    with pytest.raises(ValueError): memory_policy(180,'fast',True)

def test_edit(tmp_path):
    p=tmp_path/'in.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,8000,0,'NONE',''));w.writeframes(b''.join(struct.pack('<h',int(2000*math.sin(i*.1))) for i in range(16000)))
    r=waveform(p,32);assert r['seconds']==2 and len(r['peaks'])==32 and max(r['peaks'])>0
    with pytest.raises(ValueError): edit_music(p,tmp_path/'out.wav',0,3)
    if not ffmpeg_available():pytest.skip('ffmpeg')
    out=tmp_path/'out.wav';edit_music(p,out,.25,1.25,2,.1,.1,True);assert abs(audio_duration(out)-1)<.15
    with pytest.raises(ValueError):edit_music(p,p)

def test_draft(monkeypatch):
    from vnvoice import subtitle_ai
    def call(payload,key,model):
        assert 'chủ đề thử' in payload['contents'][0]['parts'][0]['text'];return '[Verse]\nLời mới'
    monkeypatch.setattr(subtitle_ai,'_gemini_generate',call)
    assert draft_lyrics('chủ đề thử','vi',60,'key','gemini-2.5-flash').startswith('[Verse]')

def test_low_memory_preflight_and_worker(tmp_path,monkeypatch):
    from vnvoice import native_music as m
    from types import SimpleNamespace
    import sys,json
    monkeypatch.setattr(m,'verify',lambda *a,**kw:{'ready':True})
    monkeypatch.setattr(m.psutil,'virtual_memory',lambda:SimpleNamespace(available=5*1024**3))
    with pytest.raises(RuntimeError,match='5.00 GiB'):
        m.benchmark(tmp_path,tmp_path/'out',180)
    spawn=m.subprocess.Popen
    # Real subprocess simulating an engine response, not neural inference.
    code="import wave; w=wave.open('request0.wav','wb'); w.setparams((2,2,48000,0,'NONE','')); w.writeframes(b'\\x01\\x00\\x02\\x00'*720000); w.close()"
    monkeypatch.setattr(m.subprocess,'Popen',lambda cmd,**kw:spawn([sys.executable,'-c',code],**kw))
    from pathlib import Path
    r=json.loads(Path(m.benchmark(tmp_path,tmp_path/'out',15,low_memory=True)).read_text())
    assert r['low_memory_experimental'] and r['minimum_start_ram_mib']==4096 and r['stop_ram_mib']==1024
