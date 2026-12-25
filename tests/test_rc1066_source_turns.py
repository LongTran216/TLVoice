import pytest
from vnvoice.story_narrative_resolution import resolve_source_turns
from vnvoice.story_source_ownership import Witness, resolve
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from test_rc1066_source_descriptors import build

N={'la thiên':'La Thiên','la lâm':'La Lâm'}
def run(parts,*,facts=None,blocked=()):
    rows=build(*parts);idx=CharacterIndex(rows,N,include_anchors=False)
    e=resolve_source_turns(rows,idx,facts or {},blocked=blocked)
    src=''.join(r.text for r in rows)
    for x in e.values():
        for w in x['witnesses']:assert src[w['start']:w['end']]==w['quote']
    return rows,e

@pytest.mark.parametrize('after',[
 '\nNói xong, La Thiên đi ra ngoài.',
 ' Nói xong La Thiên muốn rời đi.',
 '\nVừa dứt lời, La Thiên lại ngưng tụ huyền khí.',
 '\nVừa nói xong, khí tức trên người La Thiên lại tăng cường.',
])
def test_completion(after):
    r,e=run(('“Đi thôi!”',after));assert r[0].speaker=='La Thiên' and e[0]['rule']=='completion'

@pytest.mark.parametrize('after',[
 '\n\nNói xong, La Thiên đi ra ngoài.',
 '\nLời vừa dứt, La Thiên đi ra ngoài.',
 '\nChưa đợi hắn nói xong, La Thiên đi ra ngoài.',
 '\nNói xong, La Thiên giật mình.',
 '\nNói xong, hai người đi ra ngoài.',
 '\nNói xong, La Thiên đi ra ngoài, La Lâm đứng dậy.',
 '\nNói xong, La Thiên nghe La Lâm trả lời.',
 '\nLa Thiên không đợi La Lâm nói xong đã đứng dậy.',
])
def test_no_closure(after):
    r,e=run(('“Đi thôi!”',after));assert not e and r[0].speaker==UNKNOWN


def test_answer_event():
    r,e=run(('“Không lo.”',' La Thiên không đợi La Lâm nói xong đã đáp lời.'));assert r[0].speaker=='La Thiên' and e[0]['rule']=='explicit-answer'


def test_conflicting_prior_tag():
    r,e=run(('La Lâm nói: ','“Đi thôi!”',' Nói xong, La Thiên đi ra ngoài.'));assert not e


def test_vocative_veto():
    r,e=run(('“La Thiên, đi thôi!”',' Nói xong, La Thiên đi ra ngoài.'));assert not e


def test_blocked_name():
    r,e=run(('“Đi thôi!”',' Nói xong, La Thiên đi ra ngoài.'),blocked={'la thiên'});assert not e


def test_self_name():
    r,e=run(('La Thiên tự nhiên không sợ. Khóe miệng nhếch lên, nói: ','“La Lâm, ta La Thiên có thể không sợ ngươi.”'));assert r[1].speaker=='La Thiên' and e[1]['rule']=='self-identification'

@pytest.mark.parametrize('quote',['“Nếu ta La Thiên có thể thắng.”','“Ví dụ, ta La Thiên có thể thắng.”','“Hắn nói: ‘Ta La Thiên sẽ thắng.’”'])
def test_reported_self_name(quote):
    r,e=run(('La Thiên tự nhiên không sợ. Khóe miệng nhếch lên, nói: ',quote));assert not e


def test_new_subject_after_self_name_anchor():
    r,e=run(('La Thiên đứng lên. La Lâm cười. Khóe miệng nhếch lên, nói: ','“Ta La Thiên sẽ thắng.”'));assert not e


def test_enum_two_independent_anchors():
    r=build('La Thiên nói: ','“Thứ nhất, việc này sai.”','\n','“Thứ hai, việc kia sai.”','\n','“Thứ ba, ta không đồng ý.”',' La Thiên nói.')
    for j in (1,5):r[j].speaker='La Thiên';r[j].method='context-source-owner';r[j].review='suggested'
    idx=CharacterIndex(r,N,include_anchors=False)
    facts={1:Witness('La Thiên',0,r[0].end,r[0].text),5:Witness('La Thiên',r[6].start,r[6].end,r[6].text)}
    assert resolve_source_turns(r,idx,facts)[3]['rule']=='enumerated-turn'
    r[3].speaker=UNKNOWN;r[3].method='unknown';r[3].review='pending'
    assert not resolve_source_turns(r,idx,{1:facts[1]})
    assert not resolve_source_turns(r,idx,{1:facts[1],5:Witness('La Thiên',r[6].start,r[6].end,r[6].text,'state-pronoun')})
    r[3].speaker='La Lâm';r[3].method='manual';r[3].review='confirmed';assert not resolve_source_turns(r,idx,facts);assert r[3].speaker=='La Lâm'


def test_direct_out_excludes_pronoun():
    r=build('La Thiên gật đầu. Hắn nói: ','“Đi đi.”');idx=CharacterIndex(r,N,include_anchors=False);d={}
    resolve(r,idx,direct_out=d);assert r[1].speaker=='La Thiên' and 1 not in d
