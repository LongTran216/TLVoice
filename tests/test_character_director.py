from vnvoice.character_director import parse_story, project_db, save_chapter, load_chapter, save_binding, load_bindings, to_turns
import pytest

def test_lossless_dialogue_and_narration():
    source='Vương Dạ hỏi: “Cô đã thấy chưa?”\nTống Thi Nhị lắc đầu. “Chưa.”'
    segments=parse_story(source)
    assert ''.join(s.text for s in segments)==source
    assert len([s for s in segments if s.kind=='dialogue'])==2
    assert segments[1].speaker=='Vương Dạ'

def test_unknown_requires_review():
    segments=parse_story('“Xin chào.”')
    assert segments[0].speaker=='Chưa xác định'
    with pytest.raises(ValueError):to_turns(segments,{},unresolved="error")
    segments[0].speaker='Lan'
    assert to_turns(segments,{'Lan':'female'})[0].voice=='female'

def test_project_roundtrip(tmp_path):
    text='Đêm tối. “Ai đó?”\n'
    segments=parse_story(text)
    with project_db(tmp_path/'book.db') as db:
        save_chapter(db,'1',text,segments)
        save_binding(db,'Người kể chuyện','narrator')
        saved,restored=load_chapter(db,'1')
        assert saved==text
        assert [s.text for s in restored]==[s.text for s in segments]
        assert load_bindings(db)['Người kể chuyện']=='narrator'
