from dataclasses import replace
import pytest
import vnvoice.long_video_composer as c

@pytest.mark.parametrize('take,expected',[(.2,[]),(2,[(0,2)]),(6,[(0,2),(2,2),(4,2)]),(60,[(0,2),(29,2),(58,2)])])
def test_windows(take,expected):
    assert c._compression_windows(take)==expected

@pytest.mark.parametrize('reject,calls,crf',[(0,1,25),(1,2,25),(2,3,25),(None,3,29)])
def test_consensus(monkeypatch,tmp_path,reject,calls,crf):
    seen=[]
    def trial(src,start,span,o,work,cancel):
        accepted=len(seen)!=reject
        seen.append(start)
        candidate=replace(o,crf=29 if accepted else 25)
        return candidate,dict(crf=candidate.crf,baseline_ssim=.99,candidate_ssim=.987 if accepted else .95,sample_savings=.15,sample_seconds=span)
    monkeypatch.setattr(c,'_sample_compression_window',trial)
    opt,report=c._sample_compression('source',60,c.ComposeOptions(),tmp_path,None)
    assert opt.crf==report['crf']==crf
    assert len(seen)==calls and report['sample_seconds']==2*calls
    assert len(report['windows'])==calls
