from vnvoice.speaker_alignment import analyze_review,plan_word_regions
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T

def test_sparse_region_and_fallback(monkeypatch):
    import vnvoice.subtitle_ai as a
    import vnvoice.speaker_diarization as d
    import vnvoice.region_asr as r
    cues=[Cue(1000,3000,'你好？ 我来了。'),Cue(5000,7000,'你好？ 我来了。'),Cue(40000,42000,'other')]
    turns=[T(1000,1900,'A'),T(1950,3000,'B'),T(5000,5900,'A'),T(5950,7000,'B')]
    w1=[W('你好，',1100,1800),W('我来了。',2000,2800)]
    w2=[W('你好，',5100,5800),W('我来了。',6000,6800)]
    calls=[]
    monkeypatch.setattr(d,'diarize_video',lambda *a,**k:turns)
    def region(*a,**k):
        calls.append('region'); assert a[1]==[(750,3250),(4750,7250)];return w1
    def full(*a,**k): calls.append('full');return w1+w2
    monkeypatch.setattr(r,'recognize_word_regions',region);monkeypatch.setattr(a,'transcribe_video',full)
    result=analyze_review('v',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',regional=True)
    assert calls==['region','full'] and [p.row for p in result.proposals]==[0,1]
    assert result.regional_count==1 and result.fallback_count==1
    assert all(''.join(x.text for x in p.parts)==cues[p.row].text for p in result.proposals)
    monkeypatch.setattr(r,'recognize_word_regions',lambda *a,**k:w1+w2)
    calls.clear();result=analyze_review('v',cues,[],'zh','small',5,'balanced',0,'sherpa_onnx',regional=True)
    assert calls==[] and result.regional_count==2 and not result.fallback_count

def test_windows_do_not_overlap():
    cues=[Cue(1000,2000,'a'),Cue(2100,3100,'b')]
    w=plan_word_regions(cues,{0,1})
    assert w[0][1]<=w[1][0] and w[0][0]<=1000<2000<=w[0][1] and w[1][0]<=2100<3100<=w[1][1]

def test_regional_pcm_absolute_timestamp(monkeypatch,tmp_path):
    import sys,wave
    from types import SimpleNamespace as NS
    import vnvoice.region_asr as r
    import vnvoice.model_manager as mm
    import vnvoice.decoded_audio_cache as dc
    import vnvoice.region_model_cache as mc
    src=tmp_path/'source.wav'
    with wave.open(str(src),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(b'\x00\x00'*160000)
    monkeypatch.setattr(mm,'inspect_model',lambda m:{'ready':True,'path':str(tmp_path)})
    import shutil
    monkeypatch.setattr(dc,'prepare_audio',lambda source,target,**kw:shutil.copyfile(source,target))
    calls=[]
    class Fake:
        def transcribe(self,audio,**kw):
            calls.append(len(audio)); return [NS(start=.1,end=.8,text='hello',words=[NS(start=.1,end=.8,word='hello',probability=.9)],avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.)],NS(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',NS(WhisperModel=Fake))
    monkeypatch.setattr(mc,'acquire',lambda *a:(Fake(),False))
    monkeypatch.setattr(mc,'release',lambda:None)
    result=r.recognize_word_regions.__wrapped__(src,[(1000,2000),(5000,6000)],'en','small')
    assert calls==[16000,16000]
    assert [(w.start_ms,w.end_ms) for w in result]==[(1100,1800),(5100,5800)]
