import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries, _continuous_edge
from vnvoice.timecode_intelligence import select_ctc_regions

@pytest.mark.parametrize('offset',[0,80,159,240,319,320])
def test_short_digital_break_detected_at_every_block_alignment(offset):
    pcm=np.full(1280,1800,dtype=np.int16)
    pcm[320+offset:480+offset]=0
    assert not _continuous_edge(pcm)

def test_continuity_keeps_natural_zero_crossings():
    pcm=(1800*np.sin(np.arange(1600)*2*np.pi/80)).astype(np.int16)
    assert _continuous_edge(pcm)

@pytest.mark.parametrize('side',['head','tail'])
def test_ambiguous_extension_retained_for_review(tmp_path,side):
    pcm=np.zeros(32000,dtype='<i2');pcm[8000:19200]=1800
    if side=='head':
        cue=Cue(620,1200,'a');pcm[8240:8400]=0
    else:
        cue=Cue(500,1080,'a');pcm[17280+80:17280+240]=0
    path=tmp_path/'a.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(pcm.tobytes())
    rows,report=refine_boundaries([cue],path,[(8000,19200)])
    assert rows==[cue]
    assert report['unresolved_onset_count' if side=='head' else 'unresolved_tail_count']==1

def test_explicit_boundary_disagreement_not_lost():
    rows=[Cue(500,1200,'a')]
    spans=[(8000,20800)] # 100ms mismatch below nearest-distance threshold
    assert select_ctc_regions(rows,rows,spans)==(set(),0)
    report={'unresolved_tails':[{'row':0,'start_ms':1200,'end_ms':1300}]}
    assert select_ctc_regions(rows,rows,spans,boundary_report=report)==({0},0)

def test_explicit_disagreement_respects_budget_and_karaoke():
    rows=[Cue(500,1200,'a'),Cue(1500,2200,'b'),Cue(2500,3200,'c',karaoke=True)]
    report={'unresolved_tails':[{'row':i,'start_ms':c.end_ms,'end_ms':c.end_ms+100} for i,c in enumerate(rows)]}
    assert select_ctc_regions(rows,rows,[],per_minute=1,boundary_report=report)==({0},1)
