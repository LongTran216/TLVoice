from vnvoice.story_project_memory import load_memory
from vnvoice.character_director import project_db, save_chapter, save_alias, add_character, Segment
from vnvoice.story_scene_ai import scene_review
from test_rc466_scene_ai import fixture

def setup(tmp_path):
    p=tmp_path/'story.db';db=project_db(p)
    for chapter,name,review in [('Chuong_001','Mã Thống','confirmed'),('Chuong_003','Vương Dạ','confirmed'),('Chuong_001b','Lưu An','confirmed'),('Chuong_000','Tôn Dương','suggested')]:
        save_chapter(db,chapter,'Xin chào',[Segment(0,8,'Xin chào','dialogue',name,'manual',review)])
    save_alias(db,'Tiểu Mã','Mã Thống');db.close();return p

def test_prior_only(tmp_path):
    p=setup(tmp_path);m=load_memory(p,'Chuong_002');assert m.names==('Mã Thống',);assert m.aliases==(('Tiểu Mã','Mã Thống'),)
    assert not load_memory(p,'custom').names

def test_narrative_only(tmp_path):
    m=load_memory(setup(tmp_path),'Chuong_002')
    assert not m.hints([{'kind':'dialogue','text':'Tiểu Mã'}])['aliases']
    assert m.hints([{'kind':'narration','text':'Tiểu Mã đứng dậy.'}])['aliases']

def test_prompt_alias_and_local_evidence(tmp_path):
    _,rows=fixture();from dataclasses import replace
    texts=[r.text.replace('Mã Thống','Tiểu Mã') for r in rows];pos=0
    for i,t in enumerate(texts):rows[i]=replace(rows[i],text=t,start=pos,end=pos+len(t));pos+=len(t)
    calls=[]
    def request(e,m,p,**kw):
        calls.append(p);return {'results':[{'id':3,'speaker':'Mã Thống','evidence':[{'id':0,'quote':'La Thiên nhìn Tiểu Mã.'},{'id':4,'quote':'La Thiên nghe vậy gật đầu.'}]}]}
    out,s=scene_review(''.join(texts),rows,endpoint='x',model='x',probe=False,request=request,memory_project=(setup(tmp_path),'Chuong_002'))
    assert s['memory_groups']==1 and s['accepted']==1 and out[3].speaker=='Mã Thống'
    assert len(calls)==2 and calls[0]['project_identity_hints']==calls[1]['project_identity_hints']

def test_missing_db(tmp_path):
    p=tmp_path/'missing';assert not load_memory(p,'Chuong_002').names and not p.exists()
