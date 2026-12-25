import numpy as np
import soundfile as sf
import pytest
from vnvoice.video_tools import Cue
from vnvoice.dubbing_quality import review_dubbing
from vnvoice.speech_verification import compare_transcript

@pytest.mark.parametrize('mode',['better','worse','longer','model','off'])
def test_retry(tmp_path,mode):
    files=[tmp_path/'a.wav',tmp_path/'b.wav']; cues=[Cue(0,1000,'Xin chào'),Cue(1000,2000,'Cảm ơn')]
    for p in files: sf.write(p,np.ones(2400)*.1,24000)
    old=files[0].read_bytes(); calls=[]; voices=[]
    def reviewer(texts,paths,**kw):
        calls.append(texts)
        observed=['sai','Cảm ơn'] if len(calls)==1 else ['Xin chào' if mode!='worse' else 'sai']
        return dict(model='other' if mode=='model' and len(calls)>1 else 'medium',chunks=[dict(chunk=i+1,**compare_transcript(t,o)) for i,(t,o) in enumerate(zip(texts,observed))])
    def synth(text,out,voice):
        voices.append(voice); sf.write(out,np.ones(3000 if mode=='longer' else 2000)*.2,24000)
    def normalize(a,b): b.write_bytes(a.read_bytes())
    out,r=review_dubbing(cues,files,['A sad','B'],tmp_path,synthesize=synth,normalize=normalize,validate=lambda p:None,retry=mode!='off',reviewer=reviewer)
    assert (out[0]!=files[0])==(mode=='better')
    assert out[1]==files[1] and files[0].read_bytes()==old
    assert voices==([] if mode=='off' else ['A sad'])
    assert r['chunks'][0]['review']==(mode!='better')

def test_integration(tmp_path,monkeypatch):
    import vnvoice.service, vnvoice.speech_verification
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.sin(np.arange(12000)*.1)*.1,24000))
    monkeypatch.setattr(vnvoice.speech_verification,'review_chunks',lambda texts,paths,**kw:dict(model='small',chunks=[dict(chunk=1,**compare_transcript(texts[0],'sai'))]))
    r=render_subtitle_dubbing([Cue(0,1000,'Xin chào')],'',target_duration_ms=1000,review_only=True,verify_fit=True,quality_check=True)
    assert r['quality_model']=='small' and r['rows'][0]['quality']['review'] and r['rows'][0]['status']=='fit'
