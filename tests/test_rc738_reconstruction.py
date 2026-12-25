import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_reconstruction import reconstruct_visual
from vnvoice.hybrid_intelligence import hybrid_evidence
from vnvoice.subtitle_recovery import plan


def visual(text='你好世界', **kw):
    return dict(dict(start_ms=0,end_ms=1500,text=text,confidence=.96,count=5,review=False), **kw)


@pytest.mark.parametrize('bad', [float('nan'),float('inf'),1.01,-.1,'0.99',True,None])
def test_invalid_confidence_not_evidence(bad):
    cues=[Cue(0,500,'你好'),Cue(500,1500,'世界')]
    row=visual(confidence=bad)
    out,report=reconstruct_visual([row],cues)
    assert out==cues and report['comparisons'][0]['needs_review']
    assert hybrid_evidence(report)['counts']=={'weak_visual':1}
    assert not plan(reconstruct_visual([row],[])[1])


@pytest.mark.parametrize('parts,ocr', [(['a','b'],'ab'),(['1','23'],'123'),(['x','²'],'x 2')])
def test_lexical_boundaries(parts,ocr):
    cues=[Cue(0,500,parts[0]),Cue(500,1500,parts[1])]
    out,report=reconstruct_visual([visual(ocr)],cues)
    assert out==cues and not report['comparisons'][0]['exact']


def test_han_spaces_and_generator():
    out,report=reconstruct_visual(iter([visual('你好 世界')]),[Cue(0,500,'你好'),Cue(500,1500,'世界')])
    assert len(out)==1 and out[0].text=='你好世界'
    assert len(report['visual_original'])==1


def test_ambiguous_exact_requires_review():
    cues=[Cue(0,500,'你好'),Cue(500,1500,'世界')]
    out,report=reconstruct_visual([visual(),visual()],cues)
    assert out==cues and all(r['needs_review'] for r in report['comparisons'])
