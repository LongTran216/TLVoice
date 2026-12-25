import pytest
from vnvoice.video_tools import Cue
from vnvoice.emotion_review import seal,edit_label,reviewed_rows

def fixture(tmp_path):
    p=tmp_path/'source';p.write_bytes(b'a'); cues=[Cue(0,1000,'Xin chào',speaker='A')]
    return p,cues,seal({'rows':[dict(row=1,start_ms=0,end_ms=1000,text='Xin chào',speaker='A',emotion='neutral')]},p,cues,'zh')

def test_manual(tmp_path):
    p,c,r=fixture(tmp_path);edit_label(r,0,'angry');edit_label(r,0,'sad'); result=reviewed_rows(r,p,c,'zh');assert result[0]['emotion']=='sad' and result[0]['model_emotion']=='neutral' and result[0]['manual'];result[0]['emotion']='unknown';assert r['rows'][0]['emotion']=='sad'

@pytest.mark.parametrize('change',['source','text','speaker','language','time','label','row'])
def test_stale(tmp_path,change):
    p,c,r=fixture(tmp_path); lang='zh'
    if change=='source':p.write_bytes(b'changed')
    elif change=='text':c=[Cue(0,1000,'Khác',speaker='A')]
    elif change=='speaker':c=[Cue(0,1000,'Xin chào',speaker='B')]
    elif change=='time':c=[Cue(0,900,'Xin chào',speaker='A')]
    elif change=='language':lang='en'
    elif change=='label':r['rows'][0]['emotion']='bad'
    else:r['rows'][0]['row']=2
    with pytest.raises(ValueError):reviewed_rows(r,p,c,lang)

def test_reuse_render(tmp_path,monkeypatch):
    import numpy as np, soundfile as sf
    import vnvoice.service, vnvoice.chinese_asr, vnvoice.emotional_dubbing
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    p=tmp_path/'source.wav';sf.write(p,np.sin(np.arange(16000)*.1)*.1,16000)
    c=[Cue(0,1000,'Xin chào',speaker='A')];r=seal({'rows':[dict(row=1,start_ms=0,end_ms=1000,text='Xin chào',speaker='A',emotion='neutral')]},p,c,'zh');edit_label(r,0,'sad');calls=[]
    def synth(text,out,voice=''):
        calls.append(voice);sf.write(out,np.sin(np.arange(12000)*.1)*.1,24000)
    def forbidden(*a):raise AssertionError('Should not load SenseVoice')
    monkeypatch.setattr(vnvoice.service,'synthesize',synth);monkeypatch.setattr(vnvoice.chinese_asr,'resolve_gap_verifier',forbidden);monkeypatch.setattr(vnvoice.emotional_dubbing,'load_bank',lambda p:{'A':{'sad':'A sad'}})
    result=render_subtitle_dubbing(c,'',voice='A',target_duration_ms=1000,alignment_mode='safe',prosody_source=str(p),emotion_bank='bank.json',emotion_language='zh',emotion_report=r,review_only=True,verify_fit=True)
    assert calls==['A sad'] and result['rows'][0]['emotion']=='sad'
