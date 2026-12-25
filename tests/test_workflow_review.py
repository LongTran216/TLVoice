import ast
import json
import threading
import wave
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice import audio_tools as audio, subtitle_ai as ai
from vnvoice.video_tools import Cue

ROOT = Path(__file__).parents[1]
def test_only_queue_start_resets_cancel():
    tree = ast.parse((ROOT/'src/vnvoice/main.py').read_text(encoding="utf-8"))
    found = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and any(isinstance(c,ast.Call) and ast.unparse(c.func)=='self.cancel_event.clear' for c in ast.walk(n))]
    assert found == ['_start_next']

def test_active_worker_guard():
    tree = ast.parse((ROOT/'src/vnvoice/main.py').read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_launch_worker')
    fn.decorator_list=[]
    env={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'<test>','exec'),env)
    thread = SimpleNamespace(isRunning=lambda:True)
    obj=SimpleNamespace(thread=thread,worker=object())
    with pytest.raises(RuntimeError,match='Worker trước'):
        env['_launch_worker'](obj,lambda:None)
    assert obj.thread is thread

def test_gemini_cancel_resume(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    cancel=threading.Event(); calls=[]
    def fake(payload,*args,**kwargs):
        lines=json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
        calls.append(lines[0]['text']);cancel.set()
        return json.dumps([{'id':c['id'],'text':'dịch '+c['text']} for i,c in enumerate(lines)])
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    cues=[Cue(i*1000,(i+1)*1000,str(i)) for i in range(2)]
    with pytest.raises(InterruptedError): ai.gemini_translate_cues(cues,'en','vi','key',batch_size=1,cancel=cancel)
    assert calls==['0'] and list(tmp_path.rglob('*.json'))
    cancel.clear()
    def fake2(payload,*args,**kwargs):
        lines=json.loads(payload['contents'][0]['parts'][0]['text'])['lines'];calls.append(lines[0]['text'])
        return json.dumps([{'id':c['id'],'text':'dịch '+c['text']} for i,c in enumerate(lines)])
    monkeypatch.setattr(ai,'_gemini_generate',fake2)
    progress=[]
    result=ai.gemini_translate_cues(cues,'en','vi','key',batch_size=1,cancel=cancel,progress=lambda *x:progress.append(x))
    assert calls==['0','1'] and len(result)==2 and progress[-1][:2]==(2,2)

def wav(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(b'\0\0'*1600)

def test_audio_preserves_destination_on_failure(monkeypatch,tmp_path):
    src=tmp_path/'src.wav';wav(src);out=tmp_path/'out.wav';out.write_bytes(b'old')
    def fail(args, *, cancel=None):
        Path(args[-1]).write_bytes(b'partial')
        raise RuntimeError('failure')
    monkeypatch.setattr(audio,'_run_ffmpeg',fail)
    with pytest.raises(RuntimeError, match='failure'):audio.transcode_audio(src,out)
    assert out.read_bytes()==b'old' and not list(tmp_path.glob('.vnvoice-audio-*'))

def test_audio_no_source_overwrite(monkeypatch,tmp_path):
    src=tmp_path/'src.wav';wav(src);old=src.read_bytes()
    monkeypatch.setattr(audio,'ffmpeg_available',lambda:False)
    with pytest.raises(ValueError):audio.concat_audio([src],src)
    assert src.read_bytes()==old

def test_audio_concat_real(tmp_path):
    src=tmp_path/'src.wav';wav(src);out=tmp_path/'out.wav'
    audio.concat_audio([src,src],out)
    assert audio.audio_duration(out)==pytest.approx(.2,abs=.01)
