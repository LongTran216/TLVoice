import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice import acoustic_intelligence
from test_rc339_gap_packing import pcm, segment

@pytest.mark.parametrize('changed,expected',[(False,1),(True,2)])
def test_rejected_transcript_retry_requires_new_input(tmp_path,monkeypatch,changed,expected):
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x*.5 if changed else x,'test'))
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            # Crosses the separator: no valid proposal.
            return iter([segment(.2,1.4)]),S(language='zh')
    m=Model(); events=[]
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        assert recognize_packed(m,f,[(1000,1500),(3000,3500)],'zh',dict(beam_size=5,patience=1),progress=lambda a,b,c:events.append((a,b)))==[]
    assert m.calls==expected
    assert events==sorted(events) and events[-1]==(4,4)


def test_pack_cache_is_bound_to_actual_alternate_signal(tmp_path,monkeypatch):
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([]),S(language='zh')
    m=Model(); path=pcm(tmp_path/'x.wav',10); opts=dict(beam_size=5,patience=1)
    folder=tmp_path/'cache'
    for scale,expected in [(.5,2),(.5,2),(.25,3)]:
        monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x*scale,'test'))
        with wave.open(str(path),'rb') as f:
            assert recognize_packed(m,f,[(1000,1500)],'zh',opts,folder=folder)==[]
        assert m.calls==expected
