from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal
from vnvoice.subtitle_transaction import plan_mixed, subtitle_transaction


def test_mixed_disjoint_batch_and_original_unchanged():
    cues=[Cue(0,1000,'first',speaker='A'),Cue(2000,3000,'second',speaker='B')]
    result=plan_mixed(cues,content=[(0,'first corrected')],timing=[TimingProposal(1,2100,3100)],additions=[Cue(1100,1500,'extra')],duration_ms=4000)
    assert result==[replace(cues[0],text='first corrected'),Cue(1100,1500,'extra'),replace(cues[1],start_ms=2100,end_ms=3100)]
    assert cues[0].text=='first' and cues[1].start_ms==2000

@pytest.mark.parametrize('kwargs',[
    {'content':[(0,'new')],'timing':[TimingProposal(0,100,900)]},
    {'timing':[TimingProposal(0,0,1500)],'additions':[Cue(1200,1600,'new')]},
    {'additions':[Cue(1000,1800,'a'),Cue(1200,1500,'b')]},
    {'content':[(0,'new')],'locked':[0]},
    {'timing':[TimingProposal(0,0,1500)],'locked':[0]},
    {'additions':[Cue(3100,5000,'new')]},
    {'content':[(0,'a'),(0,'b')]},
    {'content':[(True,'new')]},
])
def test_mixed_conflicts_rejected(kwargs):
    cues=[Cue(0,1000,'first'),Cue(2000,3000,'second')]
    with pytest.raises(ValueError): plan_mixed(cues,duration_ms=4000,**kwargs)

@pytest.mark.parametrize('fail',[False,True])
def test_shared_rollback_after_refresh_failure(fail):
    data=['old','binding','source-link']
    ui=SimpleNamespace(_editor_snapshot=lambda:list(data),_editor_restore=Mock(side_effect=lambda snap:data.__setitem__(slice(None),snap)))
    def apply():
        with subtitle_transaction(ui):
            data[:]=['new','changed','changed']
            if fail: raise RuntimeError('refresh failed')
    if fail:
        with pytest.raises(RuntimeError): apply()
        assert data==['old','binding','source-link']
        ui._editor_restore.assert_called_once()
    else:
        apply(); assert data==['new','changed','changed']; ui._editor_restore.assert_not_called()
