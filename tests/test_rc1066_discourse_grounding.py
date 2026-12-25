import pytest
from threading import Event
from vnvoice.character_director import Segment
from vnvoice.story_discourse_grounding import resolve,evidence,_head
from vnvoice.story_reader_author import collect,rejection
from vnvoice.story_unified import CharacterIndex,UNKNOWN

NAMES={'an nhiên':'An Nhiên','bạch vân':'Bạch Vân','trần phong':'Trần Phong'}
def make(*items):
    rows=[];p=0
    for kind,text in items:
        rows.append(Segment(p,p+len(text),text,kind,UNKNOWN if kind=='dialogue' else 'Người kể chuyện','unknown' if kind=='dialogue' else 'rule','pending' if kind=='dialogue' else 'confirmed',kind));p+=len(text)
    return rows

def idx(r):return CharacterIndex(r,NAMES,include_anchors=False)

def test_unicode_head():
    assert _head('Lữ Bố dẫn đầu')==('Lữ Bố','dẫn đầu')
    assert _head('La Ân nhìn')==('La Ân','nhìn')
    assert _head('Thân ảnh nhìn') is None

def test_discovery_from_tag_and_other_narrative():
    r=make(('narration','La Ân đã đến. An Nhiên nhìn La Ân.\n'),('dialogue','“Đi thôi.”'),('narration',' La Ân phân phó.'))
    out=resolve(r,idx(r));assert out['additions']=={'la ân':'La Ân'} and r[1].speaker=='La Ân'
    assert r[1].review=='suggested'
    assert out['proposals'][0]['anchors'][0]['rule']=='named-after'

def test_quoted_name_not_independent_identity():
    r=make(('narration','An Nhiên nói: '),('dialogue','“La Ân!”'),('narration','\nLa Ân phân phó: '),('dialogue','“Đi thôi.”'))
    out=resolve(r,idx(r));assert not out['additions'] and r[3].speaker==UNKNOWN

def test_mentions_do_not_own_quote():
    r=make(('narration','La Ân đã đến. An Nhiên nhìn La Ân.\n'),('dialogue','“La Ân!”'))
    assert not resolve(r,idx(r))['proposals']

@pytest.mark.parametrize('lead', ['An Nhiên nhíu mày. Hắn nói: ','An Nhiên gật đầu. Hắn lắc đầu. Hắn nói: ','Tinh thần An Nhiên chấn động. Trong lòng mừng thầm, nói: '])
def test_focal_subject(lead):
    r=make(('narration',lead),('dialogue','“Đi thôi.”'))
    assert resolve(r,idx(r))['proposals'] and r[1].speaker=='An Nhiên'

@pytest.mark.parametrize('lead',['An Nhiên nhíu mày.\nHắn nói: ','An Nhiên nhíu mày. Một người khác xuất hiện. Hắn nói: ','An Nhiên nhíu mày. Bạch Vân nhìn An Nhiên. Hắn nói: ','An Nhiên nhíu mày. Nàng lắc đầu. Hắn nói: ','An Nhiên nhíu mày. Hắn định nói: ','Nếu An Nhiên nhíu mày. Hắn nói: '])
def test_no_guess_across_actor_or_scene(lead):
    r=make(('narration',lead),('dialogue','“Đi thôi.”'))
    assert not resolve(r,idx(r))['proposals']

def test_post_new_paragraph_not_speech_anchor():
    r=make(('narration','\n'),('dialogue','“Đi thôi.”'),('narration','\nBạch Vân phân phó.'))
    assert not resolve(r,idx(r))['proposals']

def test_post_next_quote_not_anchor():
    r=make(('narration','\n'),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân nói: '),('dialogue','“Không.”'))
    resolve(r,idx(r));assert r[1].speaker==UNKNOWN and r[3].speaker=='Bạch Vân'

def test_two_different_anchors_conflict():
    r=make(('narration','An Nhiên phân phó: '),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân phân phó.'))
    assert not resolve(r,idx(r))['proposals']
    a=collect(r,idx(r),grounded=True)[1];assert a.conflict and rejection(a,'An Nhiên')

def test_vocative_rejects_self():
    r=make(('narration','An Nhiên phân phó: '),('dialogue','“An Nhiên, đi thôi.”'))
    assert not resolve(r,idx(r))['proposals']

def test_audit_and_ai_veto():
    r=make(('narration','La Ân đã đến. An Nhiên nhìn La Ân.\n'),('dialogue','“Đi thôi.”'),('narration',' La Ân phân phó.'))
    a=collect(r,idx(r),grounded=True)[1];assert a.speaker_candidates==('La Ân',) and rejection(a,'An Nhiên')=='different_explicit_speaker'
    for f in a.evidence:assert 0<=f.start<f.end<=r[-1].end

def test_confirmed_unchanged():
    r=make(('narration','An Nhiên phân phó: '),('dialogue','“Đi thôi.”'));r[1].speaker='Bạch Vân';r[1].review='confirmed';r[1].method='manual'
    assert not resolve(r,idx(r))['proposals'] and r[1].speaker=='Bạch Vân'

def test_cancel():
    r=make(('narration','An Nhiên phân phó: '),('dialogue','“Đi thôi.”'));e=Event();e.set()
    with pytest.raises(InterruptedError):evidence(r,idx(r),e)

def test_correct_weak_suggestion_with_explicit_post_tag():
    r=make(('narration','\n'),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân kích động nói.'))
    r[1].speaker='An Nhiên';r[1].review='suggested';r[1].method='context-subject-tag'
    out=resolve(r,idx(r));assert len(out['corrections'])==1 and r[1].speaker=='Bạch Vân' and r[1].review=='suggested'

def test_no_correction_on_conflicting_tags():
    r=make(('narration','An Nhiên phân phó: '),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân phân phó.'))
    r[1].speaker='An Nhiên';r[1].review='suggested';r[1].method='context-subject-tag'
    assert not resolve(r,idx(r))['corrections'] and r[1].speaker=='An Nhiên'

def test_no_revision_of_imported_or_manual():
    for method in ('manual','external-imported','rule'):
        r=make(('narration','\n'),('dialogue','“Đi thôi.”'),('narration',' Bạch Vân phân phó.'))
        r[1].speaker='An Nhiên';r[1].review='suggested';r[1].method=method
        assert not resolve(r,idx(r))['corrections'] and r[1].speaker=='An Nhiên'
