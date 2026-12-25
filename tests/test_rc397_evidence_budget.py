import pytest
from vnvoice.character_director import Segment, parse_story, story_evidence
from vnvoice.story_evidence_fusion import enrich_evidence_fusion
from vnvoice.recovery_policy import DecodeBudget, needs_acoustic_ranking

KNOWN={'tiêu động trần':'Tiêu Động Trần','diệp tử thiến':'Diệp Tử Thiến'}

def run(after, speaker='Chưa xác định',method='unknown',review='pending',known=KNOWN):
    rows=[Segment(0,3,'“A”','dialogue',speaker,method,review),Segment(3,3+len(after),after,'narration')]
    enrich_evidence_fusion(rows,known)
    return rows[0]

@pytest.mark.parametrize('tag,name',[
    ('\nBác Phúc ngồi ở ghế lái bỗng nhiên lên tiếng.','Bác Phúc'),
    ('\nThấy Diệp Tử Thiến vẫn ngẩn người, Tiêu Động Trần lại lên tiếng.','Tiêu Động Trần'),
    ('\nTiêu Động Trần giơ hai ngón tay, nói với cô phục vụ.','Tiêu Động Trần'),
    ('\nĐường Lạc Tâm vuốt đầu Tiêu Động Trần, cưng chiều nói.','Đường Lạc Tâm'),
    ('\nTiêu Động Trần nói với Diệp Tử Thiến.','Tiêu Động Trần'),
    ('\nTiêu Động Trần xoa bụng, tự nhiên lẩm bẩm.','Tiêu Động Trần'),
])
def test_explicit(tag,name):
    row=run(tag)
    assert row.speaker==name and row.review=='suggested'
    assert story_evidence(row)[0]=='Phát ngôn có đối tượng'

@pytest.mark.parametrize('tag',[
    '\n\nTiêu Động Trần nói với Diệp Tử Thiến.',
    '\nTiêu Động Trần không nói với Diệp Tử Thiến.',
    '\nTiêu Động Trần nhìn Diệp Tử Thiến, cô nói.',
    '\nTiêu Động Trần nói với Diệp Tử Thiến:',
    '\nTiêu Động Trần gật đầu.',
    '\nNói rồi, Tiêu Động Trần gật đầu.',
    '\nTiêu Động Trần nói với Diệp Tử Thiến nhưng cô không nghe.',
])
def test_ambiguous(tag): assert run(tag).speaker=='Chưa xác định'

def test_conflict_and_manual():
    tag='\nTiêu Động Trần nói với Diệp Tử Thiến.'
    assert run(tag,'Diệp Tử Thiến','rule','suggested').method=='conflict'
    assert run(tag,'Diệp Tử Thiến','manual','confirmed').speaker=='Diệp Tử Thiến'
    assert run(tag,method='conflict').method=='conflict'
    assert run(tag,'Diệp Tử Thiến','external-import','suggested').speaker=='Diệp Tử Thiến'

def test_lossless():
    s='“Thiếu gia, xin hãy cẩn thận.”\nBác Phúc ngồi ở ghế lái bỗng nhiên lên tiếng.'
    rows=parse_story(s)
    assert ''.join(x.text for x in rows)==s
    assert rows[0].speaker=='Bác Phúc'

@pytest.mark.parametrize('duration',[0,-1,float('nan'),float('inf'),True,'3',None])
def test_invalid_budget(duration):
    b=DecodeBudget(3,5)
    assert not b.claim(duration) and b.calls==0 and b.seconds==0

def test_budget_ordering():
    groups=[(0,1000,[(0,1000)]),(2000,4000,[(2000,4000)])]
    assert not needs_acoustic_ranking(groups,DecodeBudget(2,3))
    assert needs_acoustic_ranking(groups,DecodeBudget(1,3))
    assert needs_acoustic_ranking(groups,DecodeBudget(2,2.9))
    assert needs_acoustic_ranking(groups,DecodeBudget(3,3,calls=1,seconds=.1))

def test_skip_ranking_when_all_fit(tmp_path,monkeypatch):
    import wave
    from vnvoice import recovery_policy
    from vnvoice.deep_gap_recovery import recover_residual
    from test_rc356_deep_recall import Model,row,wav
    def fail(*args,**kwargs): raise AssertionError('unexpected ranking')
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',fail)
    m=Model([[row(.7,1.,'a'),row(1.7,2.,'b')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500),(2000,2500)],[],'zh',{'beam_size':3,'patience':1},mode='balanced')
    assert [c.text for c in out]==['a','b'] and out.deep_report['calls']==1
    assert not out.deep_report['acoustic_ranked']

def test_ranking_retained_when_budget_insufficient(tmp_path,monkeypatch):
    import wave
    from vnvoice import recovery_policy
    from vnvoice.deep_gap_recovery import recover_residual
    from test_rc356_deep_recall import Model,row,wav
    monkeypatch.setitem(recovery_policy.POLICIES,'balanced',recovery_policy.RecoveryPolicy(1,60,0,True,False,True))
    ranked=[]
    def prioritize(groups,stream,cancel):
        ranked.extend(groups)
        return groups[::-1]
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',prioritize)
    m=Model([[row(.6,.8,'b')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=recover_residual(m,f,[(1000,1500),(2000,2500)],[],'zh',{'beam_size':3,'patience':1},mode='balanced')
    assert len(ranked)==2 and out.deep_report['acoustic_ranked']
    assert out.deep_report['calls']==1 and out.deep_report['deferred']==1
