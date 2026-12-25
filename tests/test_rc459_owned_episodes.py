import pytest
from vnvoice.character_director import parse_story, Segment
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_continuity import enrich_owned_episodes

NAMES=['La Thiên','Mã Thống']

def parse(s):
    rows=parse_story(s,known_names=NAMES)
    assert ''.join(r.text for r in rows)==s
    return [r for r in rows if r.kind=='dialogue']

def sample(a='Đây là công pháp.',b='Công pháp này rất mạnh.',c='Do đó cần tu luyện.',post='La Thiên vừa nói xong.',sep='\n'):
    return 'La Thiên nói: '+sep.join('“'+x+'”' for x in [a,b,c])+'\n'+post

@pytest.mark.parametrize('sep',['\n','\r\n','\n\n',' '])
def test_two_independent_anchors(sep):
    rows=parse(sample(sep=sep))
    assert [r.speaker for r in rows]==['La Thiên']*3
    assert rows[1].method=='context-owned-episode'

@pytest.mark.parametrize('kwargs',[{'post':'Mã Thống vừa nói xong.'},{'post':'Hắn đứng dậy.'},{'a':'Đây là công pháp?'},{'b':'Vâng, ta hiểu.'},{'b':'La Thiên, hãy nghe ta.'},{'sep':'\n***\n'}])
def test_ambiguity_rejects(kwargs):
    assert parse(sample(**kwargs))[1].method!='context-owned-episode'

def test_confirmed_conflicting_role_preserved():
    rows=[]; at=0
    for i,t in enumerate(['La Thiên nói:', '“Một.”','\n','“Hai.”','\n','“Ba.”','\nLa Thiên vừa nói xong.']):
        d=i%2; rows.append(Segment(at,at+len(t),t,'dialogue' if d else 'narration',UNKNOWN if d else 'Người kể chuyện','unknown' if d else 'rule','pending' if d else 'confirmed'));at+=len(t)
    rows[3].speaker='Mã Thống';rows[3].review='confirmed';rows[3].method='manual'
    enrich_owned_episodes(rows,CharacterIndex(rows,{n.casefold():n for n in NAMES},include_anchors=False))
    assert rows[3].speaker=='Mã Thống' and rows[3].review=='confirmed'
    assert rows[1].speaker==rows[5].speaker==UNKNOWN

def test_long_run_no_partial_commit():
    s='La Thiên nói: '+'\n'.join('“Công pháp này rất mạnh.”' for _ in range(34))+'\nLa Thiên vừa nói xong.'
    assert not any(r.method=='context-owned-episode' for r in parse(s))

def test_special_content_breaks_episode():
    s=sample(b='Đinh! Chúc mừng ký chủ thăng cấp.')
    assert not any(r.method=='context-owned-episode' for r in parse(s))

def test_unrelated_intervening_statement_is_not_inherited():
    assert parse(sample(b='Trời đang đổ mưa.'))[1].method!='context-owned-episode'

def test_discourse_elaboration_without_repeated_words():
    assert parse(sample(b='Ngoài ra cần luyện tập.'))[1].method=='context-owned-episode'

def test_combined_system_classified_before_attribution():
    rows=parse(sample(b='Đinh! Chúc mừng ký chủ thăng cấp.'))
    assert rows[1].speaker=='Hệ thống' and rows[1].subtype=='system'
