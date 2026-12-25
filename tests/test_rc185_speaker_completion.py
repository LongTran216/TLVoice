import numpy as np
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speaker_casting import independent_turns
from vnvoice import speaker_refinement as r
from vnvoice import speaker_result_cache as cache


def test_duplicate_and_nested_turns_are_not_independent():
    turns = [SpeakerTurn(0,2000,'A'), SpeakerTurn(0,2000,'A'), SpeakerTurn(100,900,'A'), SpeakerTurn(1500,2500,'A'), SpeakerTurn(3000,4000,'A')]
    assert independent_turns(turns) == [SpeakerTurn(0,2500,'A'), SpeakerTurn(3000,4000,'A')]


def test_conflicts_excluded_before_union():
    assert independent_turns([SpeakerTurn(0,2000,'A'),SpeakerTurn(1000,3000,'B'),SpeakerTurn(4000,5000,'A')]) == [SpeakerTurn(4000,5000,'A')]


def test_refinement_reuses_region_plan(monkeypatch):
    turns=[[i*2200,i*2200+2000,label,None] for i,label in enumerate('ABAB')]
    mono=np.ones(160000,dtype=np.float32)*.1
    regions=r.sample_regions(turns,16000,len(mono))
    expected=r.refine(turns,mono,16000,lambda x:[1,0])
    def forbidden(*args): raise AssertionError('duplicate sample planning')
    monkeypatch.setattr(r,'sample_regions',forbidden)
    assert r.refine(turns,mono,16000,lambda x:[1,0],regions=regions)==expected


def test_changed_wav_during_hash_not_cached(tmp_path,monkeypatch):
    import wave
    wav=tmp_path/'a.wav'
    with wave.open(str(wav),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b'\0\0'*16000)
    for name in ('segmentation.onnx','embedding.onnx'): (tmp_path/name).write_bytes(b'model')
    monkeypatch.setattr(cache,'version',lambda _: 'test')
    from vnvoice import speech_pcm_identity as pcm
    orig=pcm.soundfile_digest
    def mutate(p,cancel):
        value=orig(p,cancel)
        if p==wav:
            with wav.open('ab') as f: f.write(b'changed')
        return value
    monkeypatch.setattr(pcm,'soundfile_digest',mutate)
    assert cache.identity(wav,tmp_path,0) is None


def test_combined_speed_warning():
    from vnvoice.subtitle_dubbing import measured_span
    from vnvoice.video_tools import Cue
    row={'start_ms':0,'actual_speed':1.2,'fitted_ms':1000}
    measured_span(row,Cue(0,1000,'a'),24000,24000,24000,0,verified=True,base_speed=1.2)
    assert row['combined_filter_speed']==1.44 and row['high_combined_speed']
    measured_span(row,Cue(0,1000,'a'),24000,24000,24000,0,verified=True,base_speed=1)
    assert not row['high_combined_speed']
