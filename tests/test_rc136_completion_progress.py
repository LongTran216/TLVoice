from test_rc121_coverage import pcm
from test_rc125_recall_alignment import report as recall_report
from test_rc133_omission_recovery import report as omission_report
from vnvoice.recall_alignment import recover_aligned
from vnvoice.omission_recovery import recover_omissions
from vnvoice.video_tools import Cue
from vnvoice.asr_runtime import phase_progress

def test_recall_progress(pcm):
    events=[]; calls=[]
    def align(*args):
        calls.append(1); return (300,700)
    out=recover_aligned([],pcm,recall_report(),align,progress=phase_progress(lambda *e:events.append(e),960,975))
    assert len(calls)==1 and len(out)==1
    assert [e[0] for e in events]==[960,975]
    assert '1/1' in events[0][2]

def test_omission_progress(pcm):
    events=[]; calls=[]
    def align(*args):
        calls.append(1); return (100,800)
    out=recover_omissions([Cue(200,1200,'你走')],pcm,omission_report(),align,progress=phase_progress(lambda *e:events.append(e),975,990))
    assert len(calls)==1 and out[0].text=='你快走'
    assert [e[0] for e in events]==[975,983,990]

def test_invalid_omission_finishes(pcm):
    events=[]
    recover_omissions([],pcm,omission_report(),lambda *_:None,progress=lambda *e:events.append(e))
    assert events[-1][:2]==(2,2)

def test_fusion_sorted_and_unsorted_preserve_evidence():
    from vnvoice.fusion_review import fuse
    rows=[dict(start_ms=i*1000,end_ms=(i+1)*1000,text=f'phrase {i}',review=False) for i in range(30)]
    speech=[Cue(5000,6000,'phrase 5'),Cue(25000,26000,'phrase 25')]
    _,a=fuse(rows,speech,normalize=str.casefold)
    _,b=fuse(list(reversed(rows)),speech,normalize=str.casefold)
    assert [(x['speech_text'],x['visual_text']) for x in a['comparisons']]==[(x['speech_text'],x['visual_text']) for x in b['comparisons']]
    assert not a['unmatched_speech'] and not b['unmatched_speech']

def test_fusion_normalization_reused():
    from vnvoice.fusion_review import fuse
    calls=[]
    def normalize(t): calls.append(t); return t.casefold()
    rows=[dict(start_ms=i*1000,end_ms=(i+1)*1000,text='hello',review=False) for i in range(30)]
    speech=[Cue(i*1000,(i+1)*1000,'hello') for i in range(30)]
    _,report=fuse(rows,speech,normalize=normalize)
    assert len(report['comparisons'])==30 and calls==['hello']
