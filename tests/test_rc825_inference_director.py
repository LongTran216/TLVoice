import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.recovery_policy import DecodeBudget
from test_rc339_gap_packing import pcm, segment

@pytest.mark.parametrize('kind',['overlap','text','probability','outside','valid','segment'])
def test_packed_evidence(tmp_path,kind):
    r=segment(.1,.5,'ab')
    if kind!='segment':
        r.words=[S(start=.1,end=.3,word='a',probability=.9),S(start=.3,end=.5,word='b',probability=.9)]
        if kind=='overlap': r.words[1].start=.2
        if kind=='text': r.words[1].word='c'
        if kind=='probability': r.words[1].probability=float('nan')
        if kind=='outside': r.words[1].end=1.1
    class Model:
        def transcribe(self,*a,**kw): return iter([r]), S(language='zh')
    folder=tmp_path/'cp'
    with wave.open(str(pcm(tmp_path/'a.wav',2)),'rb') as f:
        out=recognize_packed(Model(),f,[(0,1000)],'zh',dict(beam_size=5,patience=1),folder=folder,retry=False,budget=DecodeBudget(1,10))
    valid=kind in ('valid','segment')
    assert bool(out)==valid
    assert out.packed_report['invalid_word_rows']==int(not valid)
    assert bool(list(folder.glob('gap-pack-v2-*.json')))==valid
    assert bool(list(folder.glob('gap-region-v2-*.json')))==valid

def test_rejected_words_remain_recoverable(tmp_path,monkeypatch):
    from vnvoice import acoustic_intelligence
    # Make the alternate PCM genuinely distinct, with unchanged timing.
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda a:(a*.5,'gain'))
    bad=segment(.1,.5,'ab'); bad.words=[S(start=.1,end=.4,word='a',probability=.9),S(start=.3,end=.5,word='b',probability=.9)]
    good=segment(.1,.5,'ab')
    class Model:
        calls=0
        def transcribe(self,*a,**kw):
            self.calls+=1
            return iter([bad if self.calls==1 else good]),S(language='zh')
    model=Model()
    with wave.open(str(pcm(tmp_path/'a.wav',2)),'rb') as f:
        out=recognize_packed(model,f,[(0,1000)],'zh',dict(beam_size=5,patience=1),budget=DecodeBudget(2,10))
    assert model.calls==2 and [c.text for c in out]==['ab']
    assert out.packed_report['invalid_word_rows']==1

def test_legacy_projected_checkpoint_not_trusted(tmp_path):
    from vnvoice.asr_checkpoint import save_stage
    folder=tmp_path/'cp'
    save_stage(folder,'gap-region-0-1000',[segment(.1,.5,'old')],'zh',1.)
    class Model:
        def transcribe(self,*a,**kw): return iter([segment(.1,.5,'new')]),S(language='zh')
    with wave.open(str(pcm(tmp_path/'a.wav',2)),'rb') as f:
        out=recognize_packed(Model(),f,[(0,1000)],'zh',dict(beam_size=5,patience=1),folder=folder,retry=False,budget=DecodeBudget(1,10))
    assert [c.text for c in out]==['new']
