import wave
import pytest
from vnvoice.narration_intelligence import prepare_narration
from vnvoice.narration_quality import review_narration

@pytest.mark.parametrize('text', ['10 km / h', '3 - 5 kg', '1 / 2 kg', '1 000 kg', '3. 5 kg', '5 kg · m', '5 kg^2', '− 5 kg', '3– 5 km', '5 km h'])
def test_compound_preserved(text):
    assert prepare_narration(text, True) == text

@pytest.mark.parametrize('text,expected', [('Đi 12\u00a0km.', 'Đi 12 ki lô mét.'), ('Nặng 3\u202fkg.', 'Nặng 3 ki lô gam.'), ('Dài 2\tcm.', 'Dài 2 xen ti mét.')])
def test_typographic_spaces(text, expected):
    assert prepare_narration(text, True) == expected
    assert prepare_narration(text, False) == text

def wav(path, sample, seconds):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE',''))
        f.writeframes(sample.to_bytes(2,'little',signed=True)*int(8000*seconds))
    return str(path)

def test_silent_normal_duration_flagged_without_asr(tmp_path, monkeypatch):
    paths = [wav(tmp_path/'silent.wav',0,2), wav(tmp_path/'short.wav',500,.1), wav(tmp_path/'normal.wav',500,2)]
    calls=[]
    def review(text, audio, **kwargs):
        calls.extend(audio)
        return {'model':'mock','chunks':[{'chunk':1,'cer':.5,'review':True}]}
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks', review)
    report=review_narration(['Một câu đọc đủ dài.']*3, paths, selective_asr=True)
    assert calls==[paths[1]]
    assert report['flagged']==2 and report['asr_checked']==1 and report['asr_skipped_unusable']==1
    assert report['chunks'][0]['flags']==['near_silence']
    assert report['chunks'][0]['asr_skipped']=='unusable_signal'
    assert report['chunks'][1]['asr']['chunk']==2
    assert report['chunks'][2]['flags']==[]

def test_silent_only_does_not_load_asr(tmp_path, monkeypatch):
    def fail(*args,**kw): raise AssertionError('ASR should not be called')
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',fail)
    report=review_narration(['Xin chào'],[wav(tmp_path/'a.wav',0,1)],selective_asr=True)
    assert report['flagged']==1 and report['asr_checked']==0
