import wave
from types import SimpleNamespace as S
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.dialogue_recovery import gap_review_summary
from vnvoice.video_tools import Cue
from test_rc339_gap_packing import pcm,segment


def test_reuse_after_pack_members_change(tmp_path):
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([segment(.1,.4),segment(1.2,1.5)]),S(language='zh')
    m=Model(); path=pcm(tmp_path/'x.wav',10); folder=tmp_path/'cache'
    opts=dict(beam_size=5,patience=1)
    with wave.open(str(path),'rb') as f:
        first=recognize_packed(m,f,[(1000,1500),(3000,3500)],'zh',opts,folder=folder)
        second=recognize_packed(m,f,[(3000,3500)],'zh',opts,folder=folder)
    assert m.calls==1
    assert [(c.start_ms,c.end_ms,c.text) for c in second]==[(c.start_ms,c.end_ms,c.text) for c in first[1:]]


def test_auto_does_not_reuse_individual_region(tmp_path):
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([segment(.1,.4)]),S(language='zh')
    m=Model(); path=pcm(tmp_path/'x.wav',10); folder=tmp_path/'cache'
    opts=dict(beam_size=5,patience=1)
    with wave.open(str(path),'rb') as f:
        recognize_packed(m,f,[(1000,1500),(3000,3500)],'zh',opts,folder=folder)
        before=m.calls
        recognize_packed(m,f,[(1000,1500)],'auto',opts,folder=folder)
    assert m.calls==before+1


def test_edge_advisory_does_not_exclude():
    cues=[Cue(1000,2000,'old'),Cue(4000,5000,'old')]
    plan=gap_review_summary(cues,[(2000,2150),(3000,3500),(3800,4000)],6000)
    assert plan['edge']==2
    assert plan['windows']==[(2000,2350),(2800,4000)]
    assert plan['seconds']==1.55
