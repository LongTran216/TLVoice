import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_scene_perspective import narrative_function
from vnvoice.story_unified import CharacterIndex

def run(text):
    rows=parse_story(text,known_names=['La Thiên','Mã Thống'])
    assert ''.join(r.text for r in rows)==text
    return [r.speaker for r in rows if r.kind=='dialogue']

def test_implicit_experience_chain():
    assert run('La Thiên tỉnh dậy. Đầu đau như muốn nứt ra. Những ký ức xa lạ không ngừng xuất hiện trong đầu.\n“Chuyện gì thế này?”\n“Chẳng lẽ mình đã xuyên không?”')==['La Thiên']*2

@pytest.mark.parametrize('barrier',['Mã Thống bước vào.','Một người bước vào.','***\n','Đầu của Mã Thống đau.','Nếu đầu đau.'])
def test_barrier(barrier):
    assert run('La Thiên tỉnh dậy. Đầu đau như muốn nứt ra.\n'+barrier+'\n“Không thể nào!”')==['Chưa xác định']

def test_no_anchor():
    assert run('Đầu đau như muốn nứt ra.\n“Không thể nào!”')==['Chưa xác định']

def test_no_address():
    assert run('La Thiên tỉnh dậy. Đầu đau như muốn nứt ra.\n“Ta hỏi ngươi!”')==['Chưa xác định']

def test_function():
    index=CharacterIndex([],{'la thiên':'La Thiên'})
    assert narrative_function('Đầu đau như muốn nứt ra',index)=='implicit-experience'
    assert narrative_function('Đầu đau, La Thiên nói',index)=='other'

def test_review_queue_and_score():
    from vnvoice.story_review_set import sample_review,score_review
    text='La Thiên thầm nghĩ: “Không thể nào!”\n***\n“Xin chào.”'
    rows=parse_story(text,known_names=['La Thiên'])
    review=sample_review(text,rows,2)
    assert review==sample_review(text,rows,2)
    assert score_review(text,rows,review)['precision'] is None
    for item in review['samples']:
        item['gold_kind']='character';item['gold_speaker']='La Thiên'
    result=score_review(text,rows,review)
    assert result['precision']==1 and result['coverage']==.5
    with pytest.raises(ValueError):score_review(text+'x',rows,review)
