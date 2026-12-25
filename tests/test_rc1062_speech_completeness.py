from threading import Event
from types import SimpleNamespace as S
import pytest
from vnvoice.completeness_asr import missing_parts, internal_speech_gap
from vnvoice.coverage_asr import audit_coverage
from vnvoice.omission_recovery import recover_omissions
from vnvoice.video_tools import Cue
from test_rc121_coverage import row, Model, pcm
from test_rc149_pipeline_recovery import make_pcm, run

@pytest.mark.parametrize('old,new,expected', [
    ('你走','你快走',['快']), ('你走','你赶快走',['赶快']),
    ('anh đi','anh mau đi',['mau']), ('now here','nowhere quickly',[]),
    ('你-5走','你5快走',[]), ('你1.5走','你15快走',[]),
    ('你5走','你15走',[]), ('你5走','你-5快走',[]),
    ('你5走','你5%快走',[]), ('你走','你5走',[]),
    ('you go','you - go now',[]), ('anh đi','anh đi nhé!',['nhé']),
    ('你走','你走。',[]), ('你走','你快走。',['快']),
])
def test_insertion_gate(old,new,expected):
    assert missing_parts(old,new)==expected


def test_exact_pcm_gap():
    old=row(1.35,2.35,'好')
    old.words=[S(start=1.7,end=2.35,word='好')]
    assert internal_speech_gap(old,[(21600,27200)])
    old.words[0].start=1.7-1/16000
    assert not internal_speech_gap(old,[(21600,27200)])

@pytest.mark.parametrize('text,word', [('你-5走','你5走'),('now here','nowhere'),('你走','你 走')])
def test_word_evidence(text,word):
    old=row(1,2,text);old.words=[S(start=1.5,end=2,word=word)]
    assert not internal_speech_gap(old,[(16000,24000)])


def test_contextual_diff_cache_preserves_sign(pcm):
    old=[row(0,3,'你-5走'),row(0,3,'你5走')]
    out,r=audit_coverage(Model(['你5快走','你5快走']),pcm,pcm,old,'zh',3,{'beam_size':6},contextual=True)
    assert out==old
    assert [x['original'] for x in r['possible_omissions']]==['你5走']
    assert r['completeness_diff_calls']==2 and r['completeness_diff_reused']==0


def test_selective_does_not_confirm_changed_sign(tmp_path):
    old=row(0,3,'你-5走'); old.words=[S(start=0,end=.7,word='你',probability=.95),S(start=2.2,end=3,word='-5走',probability=.95)]
    m=Model(['你5快走','你5快走'])
    out,r=run(m,make_pcm(tmp_path,30),[old],[(0,48000)],30,high_recall=True,internal_audit=True)
    assert out==[old] and m.calls==1 and not r['possible_omissions'] and r['completeness_unverified']==1


def proposal(original,candidate):
    return {'possible_omissions':[dict(start=.2,end=1.2,original=original,candidate=candidate,reason='contextual_insertion_agreement')]}

@pytest.mark.parametrize('original,candidate,current', [('你-5走','你5快走','你-5走'),('你5走','你5快走','你-5走'),('你1.5走','你1.5快走','你15走')])
def test_ctc_rejects_changed_lexical_evidence(pcm,original,candidate,current):
    r=proposal(original,candidate);c=Cue(200,1200,current);calls=[]
    assert recover_omissions([c],pcm,r,lambda *_:calls.append(1) or (100,800))==[c]
    assert not calls and r['omission_recovered']==0 and r['possible_omissions']


def test_ctc_accepts_valid_insertion(pcm):
    r=proposal('你-5走','你-5快走');c=Cue(200,1200,'你-5走',speaker='A')
    assert recover_omissions([c],pcm,r,lambda *_:(100,800))==[Cue(200,1200,'你-5快走',speaker='A')]


def test_ctc_cancel_at_completion(pcm):
    r=proposal('你走','你快走');c=Cue(200,1200,'你走');stop=Event()
    def progress(n,total,_):
        if n==total:stop.set()
    with pytest.raises(InterruptedError):recover_omissions([c],pcm,r,lambda *_:(100,800),progress=progress,cancel=stop)
    assert len(r['possible_omissions'])==1 and 'omission_recovered' not in r


def test_same_text_is_not_completeness_proof(tmp_path):
    from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues
    old=row(0,3,'你走');old.words=[S(start=0,end=.7,word='你',probability=.95),S(start=2.2,end=3,word='走',probability=.95)]
    m=Model(['你走'])
    out,r=run(m,make_pcm(tmp_path,30),[old],[(0,48000)],30,internal_audit=True)
    assert out==[old] and m.calls==1 and not r['possible_omissions']
    assert r['completeness_unverified']==r['completeness_same_text_unconfirmed']==1
    assert r['uncertain_existing'][0]['reason']=='internal_speech_gap_same_text_unconfirmed'
    d=recognition_diagnostics({'recall_audit':r})
    assert d['recall_audit']['completeness_same_text_unconfirmed']==1
    assert diagnostic_issues(d)
