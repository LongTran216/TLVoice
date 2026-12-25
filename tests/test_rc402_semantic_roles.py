import pytest
from vnvoice.story_roles import analyze_clause,enrich_roles
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import Segment,parse_story

NAMES=['Trương Phàm','Vương Tuệ','Dương Linh','Trương Hồng Thành']
INDEX=CharacterIndex([], {n.casefold():n for n in NAMES},include_anchors=False)
@pytest.mark.parametrize('clause,speaker,listener',[('Trương Phàm nhìn Vương Tuệ rồi hỏi:',NAMES[0],NAMES[1]),('Trương Phàm nghe Vương Tuệ nói:',NAMES[1],NAMES[0]),('Nghe Trương Phàm nói, Vương Tuệ đáp:',NAMES[1],NAMES[0]),('Trương Phàm chưa kịp nói thì Vương Tuệ lên tiếng:',NAMES[1],None),('Trương Phàm hỏi Vương Tuệ:',NAMES[0],NAMES[1]),('Trương Phàm nhớ tới Dương Linh rồi nói:',NAMES[0],None)])
def test_roles(clause,speaker,listener):
    r=analyze_clause(clause,INDEX);assert (r.speaker,r.listener)==(speaker,listener)
@pytest.mark.parametrize('clause',['Trương Phàm không nói:','Trương Phàm định nói:','Trương Phàm nhìn Vương Tuệ nói:','Trương Phàm nghe Vương Tuệ nói rồi Dương Linh đáp:','Trương Phàm nhớ tới lời Dương Linh nói:','Trương Phàm nhìn Vương Tuệ rồi cô nói:'])
def test_abstain(clause):assert analyze_clause(clause,INDEX) is None

def test_mentions():
    r=analyze_clause('Trương Phàm nhìn Vương Tuệ rồi nhớ tới Dương Linh rồi hỏi:',INDEX)
    assert r.mentioned==('Dương Linh',)
@pytest.mark.parametrize('speaker,method,review,expected',[(UNKNOWN,'unknown','pending',NAMES[1]),(NAMES[0],'rule','suggested',UNKNOWN),(NAMES[0],'manual','confirmed',NAMES[0]),(NAMES[0],'external-import','suggested',NAMES[0])])
def test_integrity(speaker,method,review,expected):
    a='Trương Phàm chưa kịp nói thì Vương Tuệ lên tiếng:';b='“Dương Linh!”'
    rows=[Segment(0,len(a),a,'narration'),Segment(len(a),len(a+b),b,'dialogue',speaker,method,review)]
    enrich_roles(rows,INDEX);assert rows[1].speaker==expected;assert ''.join(r.text for r in rows)==a+b

def test_integration():
    text='Trương Phàm hỏi Vương Tuệ: “Dương Linh đâu?”'
    rows=parse_story(text,known_names=NAMES);assert ''.join(r.text for r in rows)==text
    assert next(r for r in rows if r.kind=='dialogue').speaker==NAMES[0]

def test_comma_action_chain():
    r=analyze_clause('Trương Phàm nhìn Vương Tuệ, nhớ tới Dương Linh, khẽ hỏi:',INDEX)
    assert (r.speaker,r.listener,r.mentioned)==(NAMES[0],NAMES[1],(NAMES[2],))

def test_no_quoted_name_anchor():
    a='Trương Phàm nhìn Vương Tuệ rồi hỏi:';b='“Dương Linh nói gì với Trương Hồng Thành?”'
    rows=[Segment(0,len(a),a,'narration'),Segment(len(a),len(a+b),b,'dialogue',UNKNOWN,'unknown','pending')]
    enrich_roles(rows,INDEX)
    assert rows[1].speaker==NAMES[0]
