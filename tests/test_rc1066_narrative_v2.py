import hashlib
import pytest
from vnvoice.story_narrative_v2 import review,validate,target
from vnvoice.story_scene_ai import eligible,ContextTooLarge
from test_rc1066_author_continuity import rows


def fixture():
    r=rows('Không đợi hắn nói chuyện, ánh mắt Lưu Ngự chợt lóe lên, tiến lên một bước, nói: ','“Lý tổng quản, nghe ta.”','\nLý Quý im lặng. Cô gái trừng mắt nhìn Lý Quý, nói: ','“Đi thôi.”')
    r[1].speaker='Lý Quý';r[1].method='rule';r[1].review='suggested'
    return r


def provider(endpoint,model,p,verify=False,**kwargs):
    assert p['engine']=='narrative-v2' and 'candidates' not in p
    assert not any('known_speaker' in x for x in p['context'])
    vals={1:('Lưu Ngự','name',0,'ánh mắt Lưu Ngự chợt lóe lên, tiến lên một bước, nói:'),3:('Cô gái','description',2,'Cô gái trừng mắt nhìn Lý Quý, nói:')}
    return {'results':[dict(id=i,speaker=vals[i][0],identity_type=vals[i][1],evidence=[dict(id=vals[i][2],quote=vals[i][3])]) for i in p['targets'] if i in vals and any(x['id']==vals[i][2] for x in p['context'])]}


def run(r,request=provider,**kw):
    return review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=request,**kw)


def test_open_world_all_targets_and_correction():
    r=fixture();assert not eligible(r[1]) and target(r[1]);out,s=run(r)
    assert out[1].speaker=='Lưu Ngự' and out[3].speaker.startswith('Cô gái [chưa rõ tên @')
    assert out[1].method=='semantic-narrative-v2' and out[1].review=='suggested' and s['changed']==1 and s['verified_agreements']==2
    assert r[1].speaker=='Lý Quý' and ''.join(x.text for x in out)==''.join(x.text for x in r)


def test_confirmed_role_lock():
    r=fixture();r[1].review='confirmed';out,s=run(r);assert out[1]==r[1] and s['eligible']==1


def test_blind_disagreement():
    r=fixture();seen=[]
    def p(e,m,prompt,verify=False):
        seen.append(prompt);x=provider(e,m,prompt,verify)
        if verify:x['results'][0]['speaker']=None
        return x
    out,s=run(r,p);assert seen[0]==seen[1] and out[1]==r[1] and s['verified_agreements']==1


@pytest.mark.parametrize('kind',['fabricated','wrong_id','duplicate','target_quote','no_name','description_pronoun','no_narration'])
def test_bad_evidence(kind):
    r=fixture();p={'context':[dict(id=i,kind=x.kind,type=x.subtype,text=x.text) for i,x in enumerate(r)],'targets':[1]};res=provider('','',dict(p,engine='narrative-v2'))
    item=res['results'][0]
    if kind=='fabricated':item['evidence'][0]['quote']='Lưu Ngự nói.'
    if kind=='wrong_id':item['evidence'][0]['id']=999
    if kind=='duplicate':res['results'].append(item.copy())
    if kind=='target_quote':item['evidence']=[dict(id=1,quote=r[1].text)]
    if kind=='no_name':item['speaker']='Vương Đại'
    if kind=='description_pronoun':item.update(speaker='hắn',identity_type='description')
    if kind=='no_narration':item.update(speaker='Đi thôi',evidence=[dict(id=3,quote=r[3].text)])
    assert not validate(res,p,r,'hash')[0]


def test_resume(tmp_path):
    r=fixture();opts=dict(checkpoint=tmp_path/'ck.db',cache_identity='test')
    out,s=run(r,budget=1,**opts);assert s['budget_exhausted'] and out==r
    out,s=run(r,budget=1,**opts);assert s['calls']==1 and s['cached_calls']==1 and s['verified_agreements']==2
    out2,s=run(r,budget=0,**opts);assert out2==out and s['calls']==0 and s['cached_calls']==2


def test_overflow_continues():
    r=fixture()
    def p(e,m,prompt,verify=False):
        if len(prompt['targets'])>1:raise ContextTooLarge(9999,8192)
        return provider(e,m,prompt,verify)
    out,s=run(r,p);assert s['overflow_replanned_groups']==1 and s['verified_agreements']==2


def test_strong_actor_conflict():
    r=rows('La Thiên nói: ','“Đi thôi.”','\nMã Thống đứng bên cạnh. La Thiên cười. Mã Thống im lặng.')
    def p(e,m,prompt,verify=False):return {'results':[dict(id=1,speaker='Mã Thống',evidence=[dict(id=2,quote='Mã Thống đứng bên cạnh.')])]}
    out,s=run(r,p);assert out[1].speaker=='Chưa xác định'


def test_explicit_fallback_missing_runtime(monkeypatch,tmp_path):
    from vnvoice import local_ai_runtime as rt
    from vnvoice.story_narrative_v2 import analyze_project
    def fail(*a,**kw):raise RuntimeError('Model chưa cài')
    monkeypatch.setattr(rt,'managed_review',fail)
    out,s=analyze_project('La Thiên nói: “Đi thôi.”',tmp_path/'p.db',chapter_id='Chuong_001')
    assert s['failed'] and s['calls']==0 and 'Model chưa cài' in s['message'] and ''.join(x.text for x in out)=='La Thiên nói: “Đi thôi.”'


def test_output_overflow_counts_actual_requests():
    from vnvoice.story_scene_ai import OutputTooLarge
    r=fixture()
    def p(e,m,prompt,verify=False):
        if len(prompt['targets'])>1:raise OutputTooLarge('cut')
        return provider(e,m,prompt,verify)
    out,s=run(r,p);assert s['output_overflow_groups']==1 and s['calls']==5 and s['verified_agreements']==2


def test_project_report_missing_model(monkeypatch,tmp_path):
    from vnvoice import local_ai_runtime as rt
    from vnvoice.story_narrative_v2 import analyze_project
    def fail(*a,**kw):raise RuntimeError('Model chưa cài')
    monkeypatch.setattr(rt,'managed_review',fail)
    out,s=analyze_project('La Thiên nói: “Đi thôi.”',tmp_path/'p.db',chapter_id='Chuong_001',checkpoint=tmp_path/'check.db')
    import json
    from pathlib import Path
    assert json.loads(Path(s['report_path']).read_text())['failed']


def test_managed_engine2_dispatch(monkeypatch):
    from vnvoice import local_ai_runtime as rt,story_scene_ai as sa
    from contextlib import contextmanager
    from unittest.mock import Mock
    from vnvoice import resource_runtime
    @contextmanager
    def scope(**kw):yield
    monkeypatch.setattr(resource_runtime,'model_scope',scope)
    monkeypatch.setattr(rt,'start',Mock(return_value='owned'))
    monkeypatch.setattr(rt,'stop',Mock())
    monkeypatch.setattr(sa,'request_scene',provider)
    r=fixture();out,s=rt.managed_review(''.join(x.text for x in r),r,narrative_v2=True)
    assert s['engine']=='narrative-v2' and s['verified_agreements']==2
    assert rt.start.call_count==rt.stop.call_count==1
