from types import SimpleNamespace as S
import wave
from vnvoice.adaptive_asr import retry_segments

def test_adjacent_retry_one_call(tmp_path):
    path=tmp_path/'a.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000*30))
    def row(a,b,text,score):
        return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])
    rows=[row(1,2,'one',-1.5),row(2.3,3.3,'two',-1.5)]+[row(i,i+.5,'ok',-.1) for i in range(5,11)]
    class Model:
        calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([row(.2,1.2,'one',-.1),row(1.5,2.5,'two',-.1)]),None
    model=Model(); report={}
    result=retry_segments(model,path,rows,'en',{'beam_size':3},30,report=report)
    assert model.calls==1 and report['accepted']==2 and report['grouped_cues']==2
    assert [r.text for r in result]==[r.text for r in rows]

import pytest
from vnvoice.inference_director import InferenceDirector

@pytest.mark.parametrize('case',['merged','crossing','changed_text','budget'])
def test_ambiguous_group_preserves_original(tmp_path,case):
    path=tmp_path/'b.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000*30))
    def row(a,b,text,score):
        return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])
    rows=[row(1,2,'one',-1.5),row(2.3,3.3,'two',-1.5)]+[row(i,i+.5,'ok',-.1) for i in range(5,11)]
    class Model:
        calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            options={'merged':[row(.2,2.5,'one two',-.1)],
                     'crossing':[row(.2,1.2,'one',-.1),row(1.1,2.5,'two',-.1)],
                     'changed_text':[row(.2,1.2,'wrong',-.1),row(1.5,2.5,'wrong',-.1)]}
            return iter(options[case]),None
    model=Model(); report={}; budget=InferenceDirector(30)
    if case=='budget': budget.report['call_limit']=0
    out=retry_segments(model,path,rows,'en',{'beam_size':3},30,report=report,inference=budget)
    assert out==rows and report['accepted']==0
    assert model.calls==(0 if case=='budget' else 1)
    if case=='budget': assert report['budget_denied']==2 and report['deferred']==2
