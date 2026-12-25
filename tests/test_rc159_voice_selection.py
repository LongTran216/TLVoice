from dataclasses import asdict
from vnvoice.dubbing_voice_policy import effective_voice_options, effective_production
from vnvoice.autonomous import Production
from vnvoice.batch_production import config_signature
from vnvoice.video_tools import Cue


def test_toggle_is_non_destructive():
    bindings={'S1':'A','S2':'B'}
    assert effective_voice_options(False,bindings,'bank.json')==({},'')
    chosen,bank=effective_voice_options(True,bindings,'bank.json')
    assert chosen==bindings and bank=='bank.json'
    chosen.clear()
    assert bindings=={'S1':'A','S2':'B'}


def test_batch_keeps_diarization_and_legacy_mode():
    p=Production('a','b',speakers=True,voice='A',voice_map={'S2':'B'},emotion_bank='bank',use_cast_voices=False)
    effective=effective_production(p)
    assert effective.speakers and effective.voice=='A' and not effective.voice_map and not effective.emotion_bank
    assert p.voice_map=={'S2':'B'} and p.emotion_bank=='bank'
    old=asdict(p);old.pop('use_cast_voices')
    restored=Production(**old)
    assert effective_production(restored).voice_map==restored.voice_map
    assert not effective_production(restored).emotion_bank
    assert config_signature(p)!=config_signature(restored)


def test_single_and_cast_render(tmp_path,monkeypatch):
    import numpy as np
    import soundfile as sf
    import vnvoice.service
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    calls=[]
    def fake(text,path,voice=''):
        calls.append(voice)
        t=np.arange(12000)/24000
        sf.write(path,.15*np.sin(2*np.pi*180*t),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    import vnvoice.db
    monkeypatch.setattr(vnvoice.db,'get_voice',lambda name: None)
    cues=[Cue(0,1000,'a',speaker='S1'),Cue(1000,2000,'b',speaker='S2')]
    for mode,expected in [(False,['A','A']),(True,['B','C'])]:
        calls.clear()
        mapping,_=effective_voice_options(mode,{'S1':'B','S2':'C'})
        out=tmp_path/f'{mode}.wav'
        render_subtitle_dubbing(cues,str(out),voice='A',voice_map=mapping,target_duration_ms=2000,alignment_mode='adaptive',checkpoint_dir=tmp_path/'cache')
        assert calls==expected and sf.info(out).frames==48000
    calls.clear()
    render_subtitle_dubbing(cues,str(tmp_path/'again.wav'),voice='A',voice_map={},target_duration_ms=2000,alignment_mode='adaptive',checkpoint_dir=tmp_path/'cache')
    assert calls==[]
    assert [c.speaker for c in cues]==['S1','S2']


def test_casting_ignores_inactive_role_usage():
    from vnvoice.speaker_director_pro import auto_bind
    existing={'old':'A nam'}
    voices=[{'name':'A nam'},{'name':'B nam'}]
    result=auto_bind(['S1 · Nam (ước lượng)'],[],voices,existing)
    assert result=={'old':'A nam','S1 · Nam (ước lượng)':'A nam'}
    assert existing=={'old':'A nam'}
