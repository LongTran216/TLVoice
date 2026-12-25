import wave
from types import SimpleNamespace
from vnvoice import asr_runtime, chinese_asr, emotional_dubbing, runtime_diagnostics
from vnvoice.decoded_audio_cache import prepare_audio
from vnvoice.subtitle_dubbing import flag_unaligned_overlaps
from vnvoice.video_tools import Cue


def test_emotion_reuses_asr_pcm(tmp_path, monkeypatch):
    source=tmp_path/'source'; source.write_bytes(b'video')
    exe=tmp_path/'ffmpeg'; exe.write_bytes(b'executable')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(exe))
    calls=[]
    def decode(source,target,cancel=None):
        calls.append(1)
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000))
        return {'recovered':False,'duration_seconds':1}
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda *a:SimpleNamespace())
    monkeypatch.setattr(emotional_dubbing,'analyse',lambda *a,**k:[])
    cache=tmp_path/'cache'
    prepare_audio(source,tmp_path/'asr.wav',checkpoint_dir=cache)
    emotional_dubbing.analyse_source(source,[Cue(0,1000,'a')],'zh',checkpoint_dir=cache)
    assert calls==[1]


def test_overlap_nested_and_touching():
    cues=[Cue(0,1000,'a'),Cue(100,200,'b'),Cue(900,1000,'c'),Cue(1000,1200,'d')]
    rows=[dict(audio_ms=n,status='fit') for n in [1000,100,100,200]]
    flag_unaligned_overlaps(cues,rows)
    assert [r.get('overlap_ms',0) for r in rows]==[100,100,100,0]
    assert [r['status'] for r in rows]==['review','review','review','fit']


def test_overlap_uses_fitted_duration():
    cues=[Cue(0,1000,'a'),Cue(1000,2000,'b')]
    rows=[dict(audio_ms=1200,fitted_ms=1000,status='fit'),dict(audio_ms=1000,status='fit')]
    flag_unaligned_overlaps(cues,rows)
    assert all(r['status']=='fit' for r in rows)
