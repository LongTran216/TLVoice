from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.asr_word_evidence import valid_word_evidence
from vnvoice.deep_gap_recovery import project_row, recover_residual
from vnvoice.cue_review_context import core_text
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.asr_checkpoint import save_stage
from test_rc356_deep_recall import Model, row, wav


@pytest.mark.parametrize('kind', ['overlap','text','confidence','negative','boolean','blank'])
def test_shared_rejection(kind):
    r=row(.7,1.1,'ab',[S(start=.7,end=.9,word='a',probability=.9),S(start=.9,end=1.1,word='b',probability=.9)])
    w=r.words[1]
    if kind=='overlap': w.start=.8
    if kind=='text': w.word='c'
    if kind=='confidence': w.probability=float('nan')
    if kind=='negative': r.words[0].start=-.1
    if kind=='boolean': w.probability=True
    if kind=='blank': w.word=' '
    assert not valid_word_evidence(r,2)
    assert project_row(r,0,500,1500,2) is None
    assert core_text([r],500,1500)==''


def test_optional_probability_only_for_content_review():
    r=row(.7,1.1,'ab',[S(start=.7,end=1.1,word='ab')])
    assert not valid_word_evidence(r,2)
    assert core_text([r],500,1500)=='ab'
    assert project_row(r,0,500,1500,2) is None
    assert valid_word_evidence(row(.7,1.1,'ab'),2)


def test_bad_context_not_cached_and_recoverable(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cp'
    def run(m):
        with wave.open(str(p),'rb') as f:
            return recover_residual(m,f,[(1000,1500)],[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp,budget=DecodeBudget(1,10))
    bad=row(.7,1.1,'ab',[S(start=.7,end=.9,word='a',probability=.9),S(start=.8,end=1.1,word='b',probability=.9)])
    assert not run(Model([[bad]]))
    assert not list(cp.glob('gap-context-*.json'))
    good=Model([[row(.7,1.1,'fixed')]])
    assert [c.text for c in run(good)]==['fixed'] and len(good.calls)==1
    file=next(cp.glob('gap-context-*.json'))
    # Simulate old cache with correct checksum but invalid word evidence.
    save_stage(cp,file.stem,[bad],'zh',2.)
    retry=Model([[row(.7,1.1,'recovered')]])
    assert [c.text for c in run(retry)]==['recovered'] and len(retry.calls)==1
    cached=Model([])
    assert [c.text for c in run(cached)]==['recovered'] and not cached.calls
