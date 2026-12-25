from types import SimpleNamespace as S
from contextlib import contextmanager
from threading import Event
import pytest
from test_rc121_coverage import row, Model
from test_rc874_recovery_decision import pcm as nonzero_pcm

@pytest.fixture
def pcm(tmp_path):
    # VAD and simulated word evidence represent nonzero audio, not silence.
    return nonzero_pcm(tmp_path)

from test_rc149_pipeline_recovery import make_pcm, run
from vnvoice.coverage_asr import audit_coverage

@pytest.mark.parametrize('spans,retained', [([(16000,32000)],True), ([(0,8000)],False), ([],False), (None,False)])
def test_confident_words_with_internal_acoustic_gap(pcm,spans,retained):
    old=row(0,3,'你走',-.1)
    old.words=[S(start=0,end=.7,word='你',probability=.95),S(start=2.2,end=3,word='走',probability=.95)]
    m=Model(['你快走','你快走'] if retained else [])
    out,report=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':3},contextual=True,selective=True,priority_spans=iter(spans) if spans is not None else None)
    assert out==[old]
    assert report['internal_gap_retained']==int(retained)
    assert m.calls==(2 if retained else 0)
    assert len(report['possible_omissions'])==int(retained)
    assert len(report['deferred_confident'])==int(not retained)

def test_cancel_during_whisper_lease(tmp_path):
    p=make_pcm(tmp_path,3)
    cancel=Event()
    class Inference:
        @contextmanager
        def attempt(self,*args):
            cancel.set(); yield
    m=Model([])
    with pytest.raises(InterruptedError):
        run(m,p,[],[(16000,32000)],3,cancel=cancel,inference=Inference())
    assert m.calls==0

def test_partial_vad_gap_report_preserves_all_unchecked_portions(tmp_path):
    p=make_pcm(tmp_path,4)
    m=Model([''])
    out,report=run(m,p,[],[(16000,32000),(40000,41600)],4)
    assert not out and m.calls==1
    assert report['skipped_no_vad']==[dict(start=0.,end=1.),dict(start=2.,end=2.5),dict(start=2.6,end=4.)]
    assert report['deferred_short_vad']==[dict(start=2.5,end=2.6)]
    from vnvoice.recognition_report import recognition_diagnostics
    d=recognition_diagnostics({'recall_audit':report})['recall_audit']
    assert d['skipped_no_vad_count']==3 and d['deferred_short_vad_count']==1
    from vnvoice.recognition_report import diagnostic_issues
    assert any('VAD quá ngắn' in issue[2] for issue in diagnostic_issues({'recall_audit':d}))
