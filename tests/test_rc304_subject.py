import ast
from pathlib import Path
from vnvoice.character_director import parse_story, story_review_indices, to_turns

def test_story_focus():
    text='La Thiên trợn tròn hai mắt. Ánh mắt hắn đờ đẫn, cả người ngây dại:\n"Chuồng ngựa?!"\n\n"Mẹ nó, cái tình huống gì đây?"\n\nLa Thiên choáng váng. Hắn há hốc mồm, hai mắt đột nhiên mở to, rất lâu sau mới hoàn hồn.\n\n"Chuyện gì thế này?"'
    rows=parse_story(text)
    assert [s.speaker for s in rows if s.kind=='dialogue']==['La Thiên']*3
    assert all(s.review=='suggested' for s in rows if s.kind=='dialogue')
    assert ''.join(s.text for s in rows)==text

def test_blank_and_audio():
    text='Lan nói: “A.”\n\n“B.”\n\n'
    rows=parse_story(text)
    ids=story_review_indices(rows,'all')
    assert len(ids)<len(rows) and all(rows[i].text.strip() for i in ids)
    turns=to_turns(rows,{})
    assert ''.join(''.join(t.text.split()) for t in turns)==''.join(text.split())
    assert all(t.text.strip() for t in turns)

def test_explicit_actor_not_object():
    text='Mã Thống lạnh lùng cười, đi vào chuồng ngựa, một cước đá vào đùi La Thiên, đột nhiên lớn tiếng phẫn nộ quát: “Đi!”\nMã Thống đứng dậy. La Thiên đứng dậy. La Thiên nói: “A.”'
    rows=parse_story(text)
    assert [s.speaker for s in rows if s.kind=='dialogue']==['Mã Thống','La Thiên']

def test_no_focus_over_scene_break():
    text='La Thiên choáng váng.\nLa Thiên trợn tròn hai mắt.\n***\n“Đi!”'
    assert next(s for s in parse_story(text) if s.kind=='dialogue').speaker=='Chưa xác định'

def test_ai_controls_opt_in_and_manual_service_guarded():
    source=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    tree=ast.parse(source)
    fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_director_tab')
    body=ast.unparse(fn)
    # Smart analysis is an explicit command, with offline mode bypassing LLM.
    assert "('Nhanh – không dùng LLM', 'offline')" in body
    smart=ast.unparse(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_director_smart'))
    assert "if self.director_ai_mode.currentData() == 'offline'" in smart
    assert 'self._director_analyze()' in smart and 'self._director_understand()' in smart
    assert 'advanced.setVisible(False)' in body
    assert 'self.director_review_ai.setEnabled(False)' in body
    assert 'managed.clicked.connect(self._director_managed_review)' in body
