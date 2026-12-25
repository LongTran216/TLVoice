import pytest
from vnvoice.recovery_alignment import guard_speakers,align_candidates
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.subtitle_recovery import apply_recovery
from vnvoice.video_tools import Cue
from dataclasses import asdict

def candidate():
    return dict(start_ms=1000,end_ms=3000,text='我男朋友就在外面',output_index=None,original=None,accepted=True)

@pytest.mark.parametrize('turns,ok', [([SpeakerTurn(1000,3000,'A')],True),([SpeakerTurn(1000,2000,'A'),SpeakerTurn(2000,3000,'B')],False),([SpeakerTurn(1000,3000,'A'),SpeakerTurn(1500,1600,'B')],False),([],False)])
def test_guard(turns,ok):
    assert guard_speakers([candidate()],turns)[0]['accepted']==ok

@pytest.mark.parametrize('bounds,status', [((200,1800),'ctc_supported'),(None,'provisional'),((-1,1800),'provisional'),((200,2200),'provisional')])
def test_alignment(tmp_path,bounds,status):
    import numpy as np
    import soundfile as sf
    wav=tmp_path/'audio.wav';sf.write(wav,np.zeros(64000),16000)
    r=align_candidates([candidate()],wav,lambda pcm,text:bounds)
    assert r[0]['timing_status']==status
    out,_=apply_recovery([] ,dict(recovery_candidates=r),[0])
    assert out[0].start_ms==(1200 if status=='ctc_supported' else 1000)

def test_ctc_overlap():
    p=dict(candidate(),timing_status='ctc_supported',aligned_start_ms=1200,aligned_end_ms=2800)
    with pytest.raises(ValueError): apply_recovery([Cue(2000,2500,'其他')],dict(recovery_candidates=[p]),[0])

def test_rejected_not_applied():
    with pytest.raises(ValueError): apply_recovery([],dict(recovery_candidates=[dict(candidate(),accepted=False)]),[0])
