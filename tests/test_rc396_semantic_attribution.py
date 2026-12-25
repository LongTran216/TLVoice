import pytest
from vnvoice.character_director import Segment
from vnvoice.story_semantic_attribution import enrich_semantic_attribution

KNOWN={n.casefold():n for n in ('Tiêu Động Trần','Diệp Tử Thiến','Đường Lạc Tâm')}

def run(before='',after='',speaker='Chưa xác định',method='unknown',review='pending'):
    rows=[Segment(0,len(before),before,'narration'),Segment(len(before),len(before)+3,'“A”','dialogue',speaker,method,review),Segment(len(before)+3,len(before)+3+len(after),after,'narration')]
    enrich_semantic_attribution(rows,KNOWN)
    return rows[1]

@pytest.mark.parametrize('after', ['\nLúc này, Tiêu Động Trần thản nhiên lên tiếng.', '\nTiêu Động Trần xua tay, nói một cách thản nhiên.', '\nTiêu Động Trần nhìn về phía Diệp Tử Thiến, hỏi.', '\nTiêu Động Trần vội vàng xin tha.', '\nTiêu Động Trần hét lớn một tiếng, rồi đi.'])
def test_named_post(after):
    assert run(after=after).speaker=='Tiêu Động Trần'

@pytest.mark.parametrize('before',['Tiêu Động Trần gật đầu, nói: ','Tiêu Động Trần nhìn Diệp Tử Thiến, nói: ','Tiêu Động Trần nói với Diệp Tử Thiến: ','Tiêu Động Trần nói:\n'])
def test_named_pre(before):
    assert run(before=before).speaker=='Tiêu Động Trần'

@pytest.mark.parametrize('after',['\n\nTiêu Động Trần nói.', '\nTiêu Động Trần không nói.', '\nTiêu Động Trần nhìn Diệp Tử Thiến, cô nói.', '\nTiêu Động Trần nhìn Diệp Tử Thiến, Diệp Tử Thiến nói.', '\nTiêu Động Trần gật đầu.', '\nTiêu Động Trần nói:', '\nTiêu Động Trần nói,'])
def test_abstain(after):
    assert run(after=after).speaker=='Chưa xác định'

def test_conflict():
    assert run(before='Diệp Tử Thiến nói: ',after=' Tiêu Động Trần nói.').method=='conflict'

def test_manual():
    assert run(after=' Tiêu Động Trần nói.',speaker='Diệp Tử Thiến',method='manual',review='confirmed').speaker=='Diệp Tử Thiến'

def test_prior_conflict():
    assert run(after=' Tiêu Động Trần nói.',method='conflict').speaker=='Chưa xác định'

def test_no_blank_pre():
    assert run(before='Tiêu Động Trần nói:\n\n').speaker=='Chưa xác định'

def test_recovery_projection_skips_disjoint_wordless_rows(tmp_path,monkeypatch):
    import wave
    from vnvoice import deep_gap_recovery as d
    from test_rc356_deep_recall import Model,row,wav
    original=d.project_row
    calls=[]
    def counted(r,origin,a,b,length):
        calls.append((r.text,a,b))
        return original(r,origin,a,b,length)
    monkeypatch.setattr(d,'project_row',counted)
    m=Model([[row(.7,1.,'a'),row(1.2,1.4,'old'),row(1.7,2.,'b'),row(2.7,3.,'c')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        out=d.recover_residual(m,f,[(1000,1500),(2000,2500),(3000,3500)],[],'zh',{'beam_size':3,'patience':1},mode='balanced')
    assert [c.text for c in out]==['a','b','c']
    assert len(calls)==3  # prior exhaustive path: 4*3=12
    assert out.deep_report['calls']==1
