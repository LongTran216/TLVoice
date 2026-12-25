import pytest
from vnvoice.character_director import parse_story

def run(s):
    rows=parse_story(s,known_names=['La Thiên','Mã Thống'])
    assert ''.join(x.text for x in rows)==s
    assert all(s[x.start:x.end]==x.text for x in rows)
    return [x for x in rows if x.kind=='dialogue']

@pytest.mark.parametrize('body',['Chẳng lẽ mình đã xuyên không?', 'Mình phải tìm hiểu.', 'Không thể nào!','Ta phải rời đi.'])
def test_explicit_unquoted(body):
    r=run('La Thiên thầm nghĩ: '+body+'\nHắn đứng dậy.')
    assert [(x.text,x.speaker,x.subtype) for x in r]==[(body,'La Thiên','thought')]

@pytest.mark.parametrize('s',['La Thiên thầm nghĩ: Mã Thống đã đi.','La Thiên thầm nghĩ: Mình phải đi. Hắn đứng dậy.','La Thiên nói: Mình phải đi.','Chẳng lẽ mình đã xuyên không?','La Thiên thầm nghĩ: Ta sẽ nói với ngươi.','Nếu La Thiên thầm nghĩ: Mình phải đi.'])
def test_abstain(s):assert not run(s)

def test_quoted_unchanged():
    r=run('La Thiên thầm nghĩ: “Mình phải đi.”')
    assert len(r)==1 and r[0].speaker=='La Thiên'

def test_crlf():
    assert run('La Thiên thầm nghĩ: Mình phải đi.\r\nHắn đứng dậy.')[0].subtype=='thought'

def test_definition_not_dialogue():
    assert not run('“Cuồng Bạo” là gì?\nLà thần thông mà Bạo Lực Kim Cương Viên lĩnh ngộ được.')

def test_definition_without_answer():
    assert len(run('“Cuồng Bạo” là gì?\nHắn nhìn quanh.'))==1
