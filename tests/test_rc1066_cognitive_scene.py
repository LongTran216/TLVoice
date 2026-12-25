from dataclasses import replace
from vnvoice.character_director import Segment
from vnvoice.story_scene_ai import scene_windows, prioritize_windows, scene_review, eligible
from vnvoice.story_ai_presets import review_summary
from test_rc466_scene_ai import fixture, reply

U='Chưa xác định'
def build(texts):
    out=[]; pos=0
    for kind,text in texts:
        out.append(Segment(pos,pos+len(text),text,kind,U if kind=='dialogue' else 'Người kể chuyện','unknown' if kind=='dialogue' else 'rule','pending' if kind=='dialogue' else 'confirmed'));pos+=len(text)
    return out

def test_pack_targets_once_without_crossing_boundaries():
    rows=build([('narration','La Thiên nói. '*15)]+[('dialogue','“Đi thôi.”') if i%2==0 else ('narration','La Thiên đi. '*4) for i in range(60)]+[('narration','***'),('dialogue','“Chờ đã.”')])
    windows=list(scene_windows(rows,max_chars=900,max_targets=8))
    assert [j for a,b,t in windows for j in t]==[i for i,r in enumerate(rows) if eligible(r)]
    assert all(rows[b-1].end-rows[a].start<=900 and len(t)<=8 and not a<61<b for a,b,t in windows)

def test_context_not_artificially_limited_to_twelve_rows():
    rows=build([('narration','La Thiên đứng đó. ')]+[('dialogue','“Ừ.”') for _ in range(35)])
    a,b,t=next(iter(scene_windows(rows,max_chars=5200,max_targets=2)))
    assert a==0 and b==len(rows)

def test_context_balanced_by_chars():
    rows=build([('narration','x'*100) for _ in range(25)]+[('dialogue','“Đi.”')]+[('narration','y'*100) for _ in range(25)])
    a,b,t=next(iter(scene_windows(rows,max_chars=1005,max_targets=1)))
    assert abs((25-a)-(b-26))<=1 and b-a==11

def test_priority_and_resume():
    rows=build([('dialogue','“A.”'),('narration','***'),('dialogue','“B.”'),('dialogue','“C.”')]);rows[0].speaker='La Thiên'
    w=list(scene_windows(rows));ordered=prioritize_windows(rows,w)
    assert ordered[0][2]==[2,3]
    rows[2].speaker='Mã Thống';rows[2].method='semantic-scene'
    assert prioritize_windows(rows,w)==ordered

def test_counts_distinguish_agreement_from_change():
    s,r=fixture();r[3].speaker='Mã Thống'
    out,stats=scene_review(s,r,endpoint='x',model='x',probe=False,request=lambda *a,**k:reply())
    assert stats['verified_agreements']==1 and stats['accepted']==0
    assert stats['completed_targets']==2 and stats['remaining_targets']==0
    assert 'đồng thuận AI (chưa xác nhận)' in review_summary(stats)

def test_budget_reporting():
    s,r=fixture();out,stats=scene_review(s,r,endpoint='x',model='x',probe=False,request=lambda *a,**k:reply(),budget=1)
    assert stats['request_upper_bound']==2 and stats['planned_targets']==2 and stats['completed_targets']==0 and stats['remaining_targets']==2

def test_prompt_is_blind_and_same_source():
    s,r=fixture();seen=[]
    def req(e,m,p,**k):
        seen.append((p,k['verify']));return reply()
    out,stats=scene_review(s,r,endpoint='x',model='x',probe=False,request=req)
    assert len(seen)==2 and seen[0][1] is False and seen[1][1] is True
    assert seen[0][0]['context']==seen[1][0]['context'] and 'previous_answer' not in seen[1][0]
    assert ''.join(x.text for x in out)==s

def test_truncated_model_output_rejected(monkeypatch):
    import json, pytest
    from vnvoice import story_scene_ai as mod
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,*args):return json.dumps({'choices':[{'finish_reason':'length','message':{'content':'{"results": []}'}}]}).encode()
    class Opener:
        def open(self,*args,**kwargs):return Response()
    monkeypatch.setattr(mod,'build_opener',lambda *args:Opener())
    with pytest.raises(ValueError,match='bị cắt'):
        mod.request_scene('http://127.0.0.1:8080/v1/chat/completions','qwen',{'targets':[1]})
