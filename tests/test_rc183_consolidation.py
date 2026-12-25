from test_rc121_coverage import pcm
from test_rc133_omission_recovery import report
from vnvoice.recall_alignment import recover_aligned
from vnvoice.omission_recovery import recover_omissions
from vnvoice.recognition_performance import ctc_window_key
from vnvoice.video_tools import Cue
from unittest.mock import patch
import wave
import pytest


def recall():
    return dict(recovered=0, unresolved=[dict(start=.2,end=1.2,independent='你快走',independent_checked=True,reason='independent_only_no_verified_timecode')])


def test_ctc_cross_stage_reuse(pcm,tmp_path):
    r=recall()
    assert recover_aligned([],pcm,r,lambda *_:(100,800),checkpoint=tmp_path)==[Cue(300,1000,'你快走')]
    r=report()
    with patch.object(wave.Wave_read,'readframes',side_effect=AssertionError('PCM reread')):
        assert recover_omissions([Cue(200,1200,'你走')],pcm,r,lambda *_:pytest.fail('duplicate CTC'),checkpoint=tmp_path)==[Cue(200,1200,'你快走')]
    assert r['ctc_cache_hits']==1 and r['omission_recovered']==1


def test_exact_key():
    a=ctc_window_key(3200,19200,'你快走')
    assert a!=ctc_window_key(3201,19200,'你快走')
    assert a!=ctc_window_key(3200,19200,'你走')


def test_recall_invalid_result(pcm):
    r=recall()
    assert recover_aligned([],pcm,r,lambda *_:42)==[]
    assert r['unresolved']


def test_omission_does_not_override_protection(pcm,tmp_path):
    recover_aligned([],pcm,recall(),lambda *_:(100,800),checkpoint=tmp_path)
    c=Cue(200,1200,'你走',karaoke=True)
    assert recover_omissions([c],pcm,report(),lambda *_:pytest.fail('protected'),checkpoint=tmp_path)==[c]
