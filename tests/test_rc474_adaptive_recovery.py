import wave
import numpy as np
from vnvoice.dialogue_recovery import adjacent_repeat_candidates
from vnvoice.video_tools import Cue
from vnvoice.independent_gap_review import independent_review
from vnvoice import recovery_policy as rp
from test_rc473_acoustic_priority import setup
from test_rc342_acoustic_planning import write


def test_adjacent_repeat_only():
    old=[Cue(1000,2000,'你好！'),Cue(4000,5000,'你好'),Cue(6000,7000,'Phụ đề mới')]
    proposals=[Cue(2000,2250,'你好'),Cue(3600,3950,'你好'),Cue(2600,3000,'你好'),Cue(2000,2300,'你好啊'),Cue(7000,7200,'Phụ đề mới')]
    assert adjacent_repeat_candidates(old,proposals)=={0,1}
    assert len(proposals)==5


def test_silence_removed_before_ranking(tmp_path,monkeypatch):
    model=setup(monkeypatch)
    data=np.zeros(48000,dtype=np.int16); data[16000:24000]=1
    p=write(tmp_path/'x.wav',data)
    def fail(*a): raise AssertionError('unnecessary ranking')
    monkeypatch.setattr(rp,'rank_evidence_groups',fail)
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(0,500),(1000,1500),(2000,2500)],[],'zh','sensevoice',budget=rp.DecodeBudget(1,.5))
    assert model.calls==1 and out[0].start_ms==1000
    assert out.independent_report['silent']==2 and out.independent_report['deferred']==0


def test_remaining_clipped(tmp_path,monkeypatch):
    setup(monkeypatch)
    p=write(tmp_path/'x.wav',np.zeros(16000,dtype=np.int16))
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(-500,2000),(3000,4000)],[],'zh','sensevoice')
    assert out.independent_report['remaining_ms']==1000
