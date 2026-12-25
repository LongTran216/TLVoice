import pytest
from vnvoice.character_director import Segment
from vnvoice.story_perspective import enrich_perspective
from vnvoice.story_unified import CharacterIndex

def run(before,after,method='unknown',review='pending',speaker='Chưa xác định'):
    rows=[Segment(0,len(before),before,'narration'),Segment(len(before),len(before)+6,'“Sao?”','dialogue',speaker,method,review),Segment(len(before)+6,len(before)+6+len(after),after,'narration')]
    index=CharacterIndex(rows,{'tần dịch':'Tần Dịch'})
    enrich_perspective(rows,index)
    assert rows[1].speaker==speaker and rows[1].method==method and rows[1].review==review
    return rows[1].subtype

@pytest.mark.parametrize('before,after',[('Tần Dịch thầm nghĩ: ',''),('Tần Dịch tự nhủ: ',''),('', '\nNghi vấn này vừa lóe lên trong đầu.'),('', ' Tần Dịch tiếc nuối nghĩ.'),('Tần Dịch trong lòng tự hỏi: ','')])
def test_thought(before,after):assert run(before,after)=='thought'
@pytest.mark.parametrize('before,after',[('Tần Dịch định thầm nghĩ: ',''),('Tần Dịch hỏi: ','\nÝ nghĩ này vừa lóe lên.'),('', '\n\nTần Dịch thầm nghĩ.'),('', ' Tần Dịch thầm nghĩ: '),('', ' Tần Dịch nói.'),('Tần Dịch nói: ','')])
def test_abstain(before,after):assert run(before,after)==''
def test_protect():
    assert run('Tần Dịch thầm nghĩ: ','',review='confirmed')==''
    assert run('Tần Dịch thầm nghĩ: ','',method='external-import')==''
    assert run('', ' Tần Dịch tiếc nuối nghĩ.',speaker='Tiểu Hi')==''

def test_hypothetical_and_negated():
    assert run('Nếu Tần Dịch thầm nghĩ: ','')==''
    assert run('Tần Dịch không hề thầm nghĩ: ','')==''

def test_pipeline_and_storage(tmp_path):
    from vnvoice.character_director import parse_story, project_db, save_chapter, load_chapter
    text='Tên gọi là “Hỏa”.\n“Đây là đâu?”\nNghi vấn này vừa lóe lên trong đầu.\nLan nói: “Đi thôi.”'
    rows=parse_story(text,known_names=['Lan'])
    assert ''.join(r.text for r in rows)==text
    assert [r.subtype for r in rows if r.kind=='dialogue']==['thought','dialogue']
    with project_db(tmp_path/'story.db') as db:
        save_chapter(db,'one',text,rows)
        restored=load_chapter(db,'one')
        assert restored[0]==text
        assert [r.subtype for r in restored[1] if r.kind=='dialogue']==['thought','dialogue']


def test_thought_not_interaction():
    from vnvoice.character_director import parse_story
    from vnvoice.story_interaction import graph
    text='“Đây là đâu?”\nNghi vấn này vừa lóe lên trong đầu.\nLan nói: “Đi thôi.”'
    rows=parse_story(text,known_names=['Lan'])
    turns=graph(rows,CharacterIndex(rows,{'lan':'Lan'}))
    assert len(turns)==1
    assert rows[next(iter(turns))].text=='“Đi thôi.”'
