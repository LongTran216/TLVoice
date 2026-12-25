import pytest
from vnvoice.character_director import parse_story, story_evidence, to_turns
from vnvoice.model_lease_policy import idle_seconds,GIB
from vnvoice.story_sequence import solve_addressed
from vnvoice.character_director import Segment

NAMES={'la thiên':'La Thiên','phùng lôi':'Phùng Lôi','mã thống':'Mã Thống'}

def sample(question='Phùng Lôi, ngươi đã chuẩn bị chưa?',reply='Vâng, đã xong.',gap='\n',tail='\nLa Thiên nói: ',review='pending'):
    parts=['La Thiên hỏi: ',f'“{question}”',gap,f'“{reply}”',tail,'“Đi thôi.”']; rows=[];pos=0
    for i,t in enumerate(parts):
        rows.append(Segment(pos,pos+len(t),t,'dialogue' if i%2 else 'narration','Chưa xác định' if i==3 else 'La Thiên' if i%2 else 'Người kể chuyện','unknown' if i==3 else 'rule',review if i==3 else 'confirmed'));pos+=len(t)
    return ''.join(parts),rows

def test_sequence():
    text,rows=sample();solve_addressed(text,rows,NAMES)
    assert rows[3].speaker=='Phùng Lôi' and rows[3].review=='suggested'
    assert story_evidence(rows[3])[0]=='Chuỗi hội thoại'
    assert ''.join(r.text for r in rows)==text

@pytest.mark.parametrize('kw',[{'question':'Ngươi đã gặp Phùng Lôi chưa?'},{'question':'Phùng Lôi, Mã Thống đâu?'},{'reply':'Ai vậy?'},{'gap':'\n***\n'},{'tail':'\nMã Thống nói: '},{'tail':'\nBa ngày sau, La Thiên nói: '},{'review':'confirmed'}])
def test_abstain(kw):
    text,rows=sample(**kw);solve_addressed(text,rows,NAMES);assert rows[3].speaker=='Chưa xác định'

@pytest.mark.parametrize('snapshot',[{'available':float('nan')},{'available':float('inf')},{'available':8*GIB,'total':'bad'},{'available':8*GIB,'total':4*GIB},{'available':8*GIB,'total':float('nan')}])
def test_invalid_ram(snapshot):
    assert idle_seconds(snapshot,'balanced',tts=True)==0
    assert idle_seconds(snapshot,'balanced',tts=False)==0

def test_valid_ram():
    assert idle_seconds({'available':8*GIB,'total':16*GIB},'balanced',tts=True,reused=True)==180

def test_integration():
    text,_=sample();rows=parse_story(text,known_names=['La Thiên','Phùng Lôi']);assert ''.join(r.text for r in rows)==text
    assert [r.speaker for r in rows if r.kind=='dialogue']==['La Thiên','Phùng Lôi','La Thiên']
