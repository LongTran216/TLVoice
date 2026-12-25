import pytest
from vnvoice.character_director import (parse_story, retain_confirmed, refresh_quote_runs,
    project_db, save_chapter, save_alias, add_character, analyze_story_project, Segment)
from vnvoice.story_project_memory import ProjectMemory
from vnvoice.story_scene_ai import validated
from vnvoice.story_unified import CharacterIndex

A, B, U = 'Lâm Phong', 'Tô Vân', 'Chưa xác định'
ALIAS = {'Phong ca': A}

def dialogue(rows):
    return [r for r in rows if r.kind == 'dialogue']

def preserve(rows,text):
    assert ''.join(r.text for r in rows)==text
    assert all(text[r.start:r.end]==r.text for r in rows)

@pytest.mark.parametrize('body,expected',[
    ('Phong ca, đợi đã!',[A,U,U]),
    ('PHONG CA ơi, nghe ta nói!',[A,U,U]),
    ('Ta từng gặp Phong ca.',[A,A,A]),
    ('Tô Vân, đợi đã!',[A,A,A]),
])
def test_manual_alias_turn(body,expected):
    text=f'“Đi thôi.” “{body}” “Ta còn việc.”'
    rows=parse_story(text,known_names=[A,B],aliases=ALIAS)
    first=dialogue(rows)[0]
    retain_confirmed(rows,[(first.start,first.end,first.text,A)],aliases=ALIAS,known_names=[A,B])
    assert [r.speaker for r in dialogue(rows)]==expected
    assert first.review=='confirmed'
    preserve(rows,text)

@pytest.mark.parametrize('aliases,known',[
    ({'Phong ca':A,'PHONG CA':B},[A,B]),
    ({'Phong ca':A},[A,B,'Phong ca']),
    ({'Phong ca':A,A:B},[A,B]),
])
def test_ambiguous_alias_not_veto(aliases,known):
    text='“Đi thôi.” “Phong ca, đợi đã!”'
    rows=parse_story(text)
    d=dialogue(rows); d[0].speaker=A;d[0].review='confirmed';d[0].method='manual'
    refresh_quote_runs(rows,aliases=aliases,known_names=known)
    assert d[1].speaker==A
    preserve(rows,text)

def test_confirmed_reply_protected():
    text='“Đi thôi.” “Phong ca, đợi đã!” “Ta biết.”'
    rows=parse_story(text); d=dialogue(rows)
    retain_confirmed(rows,[(r.start,r.end,r.text,n) for r,n in zip(d,[A,B])],aliases=ALIAS)
    assert [r.speaker for r in d]==[A,B,B]
    assert [r.review for r in d[:2]]==['confirmed','confirmed']
    preserve(rows,text)

def test_project_reanalysis_with_saved_anchor(tmp_path):
    text='“Đi thôi.” “Phong ca, đợi đã!” “Ta còn việc.”'
    rows=parse_story(text);first=dialogue(rows)[0];first.speaker=A;first.review='confirmed';first.method='manual'
    db=project_db(tmp_path/'p.db')
    try:
        add_character(db,A);save_alias(db,'Phong ca',A);save_chapter(db,'Chuong_001',text,rows)
    finally:db.close()
    out=analyze_story_project(text,tmp_path/'p.db',chapter_id='Chuong_001')
    assert [r.speaker for r in dialogue(out)]==[A,U,U]
    preserve(out,text)

@pytest.mark.parametrize('text,kind,typ,expected',[
    ('Cuốn sách mang tên “Lâm Phong”.','narration','narration',False),
    ('Cuốn sách mang tên “Phong ca”.','narration','narration',False),
    ('Lâm Phong đứng dậy.','narration','narration',True),
    ('Phong ca đứng dậy.','narration','narration',True),
    ('Người chơi: Lâm Phong','narration','info',False),
    ('“Lâm Phong”','dialogue','dialogue',False),
    ('Lời đồn “Lâm Phong chưa tới','narration','narration',False),
])
def test_memory_only_unquoted_narration(text,kind,typ,expected):
    m=ProjectMemory((A,),tuple(ALIAS.items()))
    hints=m.hints([{'text':text,'kind':kind,'type':typ}])
    assert bool(hints['known_names'] or hints['aliases'])==expected

@pytest.mark.parametrize('narrative,citation,typ,accepted',[
    ('Hắn đọc sách “Lâm Phong”.','Lâm Phong','narration',False),
    ('Hắn đọc sách “Phong ca”.','Phong ca','narration',False),
    ('Lâm Phong nhìn cuốn sách “Bí kíp”.','Lâm Phong nhìn cuốn sách “Bí kíp”.','narration',True),
    ('Phong ca đứng dậy.','Phong ca đứng dậy.','narration',True),
    ('Người chơi: Lâm Phong','Lâm Phong','info',False),
    ('Xlâm Phong đứng dậy.','lâm Phong','narration',False),
])
def test_scene_citation_mask_in_full_row(narrative,citation,typ,accepted):
    texts=[narrative,'“Đi thôi.”','Hắn chờ một lát.']; kinds=['narration','dialogue','narration']; pos=0;rows=[]
    for t,k in zip(texts,kinds):
        rows.append(Segment(pos,pos+len(t),t,k));pos+=len(t)
    prompt={'context':[{'id':i,'kind':k,'type':typ if i==0 else k,'text':t} for i,(t,k) in enumerate(zip(texts,kinds))],
            'targets':[1],'candidates':[A], 'project_identity_hints':{'aliases':[{'alias':'Phong ca','canonical':A}]}}
    result={'results':[{'id':1,'speaker':A,'evidence':[{'id':0,'quote':citation},{'id':2,'quote':texts[2]}]}]}
    assert bool(validated(result,prompt,rows,CharacterIndex(rows,{})))==accepted

def test_manual_correction_to_alias_owner_invalidates_previous_run():
    text='Tô Vân nói: “Đi thôi.” “Phong ca, đợi đã!” “Ta còn việc.”'
    rows=parse_story(text,known_names=[A,B],aliases=ALIAS)
    d=dialogue(rows); assert [r.speaker for r in d]==[B,B,B]
    retain_confirmed(rows,[(d[0].start,d[0].end,d[0].text,A)],aliases=ALIAS,known_names=[A,B])
    assert [r.speaker for r in d]==[A,U,U]
    assert refresh_quote_runs(rows,aliases=ALIAS,known_names=[A,B])==0
    preserve(rows,text)

@pytest.mark.parametrize('middle,split', [('Hắn đọc sách “Ba ngày sau”.',False),('Ba ngày sau, hắn trở về.',True)])
def test_scene_break_only_from_narration(middle,split):
    from vnvoice.story_scene_ai import scene_windows
    texts=['“Đi thôi.”',middle,'“Ta còn việc.”']; rows=[];pos=0
    for i,t in enumerate(texts):
        rows.append(Segment(pos,pos+len(t),t,'narration' if i==1 else 'dialogue','Người kể chuyện' if i==1 else U,'unknown','pending'));pos+=len(t)
    windows=list(scene_windows(rows))
    assert len(windows)==(2 if split else 1)

def test_ui_manual_paths_pass_aliases():
    import ast
    from pathlib import Path
    module=ast.parse((Path(__file__).parents[1]/'src/vnvoice/story_workspace_controller.py').read_text(encoding='utf-8'))
    for method in ('_director_speaker_changed','_director_assign_selected'):
        f=next(n for n in ast.walk(module) if isinstance(n,ast.FunctionDef) and n.name==method)
        calls=[n for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='refresh_quote_runs']
        assert len(calls)==1 and {'aliases','known_names'} <= {k.arg for k in calls[0].keywords}
