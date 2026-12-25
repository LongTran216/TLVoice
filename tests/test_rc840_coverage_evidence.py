from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.coverage_asr import audit_coverage
from vnvoice.completeness_asr import project
from vnvoice.asr_checkpoint import save_stage


def row(kind='valid'):
    r=S(start=.1,end=.8,text='ab',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[S(start=.1,end=.4,word='a',probability=.9),S(start=.4,end=.8,word='b',probability=.9)])
    if kind=='overlap': r.words[1].start=.3
    if kind=='text': r.words[1].word='c'
    if kind=='outside': r.words[1].end=1.1
    if kind=='probability': r.words[1].probability=1.1
    if kind=='segment': r.words=[]
    return r

class Model:
    def __init__(self,kind): self.kind=kind; self.calls=0
    def transcribe(self,*a,**kw): self.calls+=1; return iter([row(self.kind)]),None

@pytest.fixture
def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000)
    return p

@pytest.mark.parametrize('kind',['overlap','text','outside','probability','valid','segment'])
def test_coverage_agreement_requires_evidence(pcm,tmp_path,kind):
    cp=tmp_path/'cp'; m=Model(kind)
    out,rep=audit_coverage(m,pcm,pcm,[],'zh',1,{'beam_size':5},checkpoint=cp,adaptive=True)
    good=kind in ('valid','segment')
    assert bool(out)==good
    assert rep['invalid_evidence_decodes']==(0 if good else 2)
    assert len(list(cp.glob('*.json')))==(2 if good else 0)
    assert bool(rep['unresolved'])!=good

@pytest.mark.parametrize('kind',['overlap','text','outside','probability'])
def test_projection_rejects_malformed_or_clipped_words(kind):
    assert project([row(kind)],0,0,1) is None


def test_bad_cache_retried(pcm,tmp_path):
    cp=tmp_path/'cp'
    save_stage(cp,'recall-exact-0-16000-original-1-None',[row('overlap')],'zh',1)
    m=Model('valid')
    out,rep=audit_coverage(m,pcm,pcm,[],'zh',1,{'beam_size':5},checkpoint=cp,adaptive=True)
    assert out and m.calls==2 and rep['invalid_evidence_cache_hits']==1
    m=Model('valid')
    out,rep=audit_coverage(m,pcm,pcm,[],'zh',1,{'beam_size':5},checkpoint=cp,adaptive=True)
    assert out and m.calls==0 and rep['cache_hits']==2
