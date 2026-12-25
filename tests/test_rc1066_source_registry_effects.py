import pytest
from vnvoice.story_structure import contextual_effect,content_type,classify_quote
from vnvoice.story_source_ownership import Witness,expand_source_index,recover_new_identity_tags
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.character_director import parse_story
from test_rc1066_cognitive_scene import build

@pytest.mark.parametrize('body,before,after',[
 ('Phanh!','Một quyền trọng kích vào phần bụng La Ân.\n','\nLa Ân loạng choạng.'),
 ('Oanh!','Hai nắm đấm oanh kích ra.\n','\nNgực hắn đau nhói.'),
 ('Phanh, phanh...','Hai nắm đấm oanh kích vào ngực.\n',''),
 ('BA~!','Một cái tát giáng xuống.\n',''),
 ('Vèo!','Viên đá nhỏ bắn ra.\n',''),
 ('Vút, vút...','Một cây xương cốt bay ra.\n',''),
 ('PHỐC...','', '\nMột ngụm máu tươi phun ra.'),
 ('Ông...','', '\nTrong cơ thể một trận vù vù vang lên.'),
 ('Rầm rầm...','', '\nHai cây đại thụ đổ sập.'),
])
def test_effect_evidence(body,before,after):
    assert contextual_effect(body,before,after)
    source=before+'“'+body+'”'+after
    assert classify_quote(source,len(before),len(before)+len(body)+2)=='effect'

@pytest.mark.parametrize('body,before,after',[
 ('Ha ha ha...','Một cái tát giáng xuống.',''),
 ('A...','Hai nắm đấm oanh kích ra.',''),
 ('Ông!','', 'Người đàn ông đứng dậy.'),
 ('Oanh!','Minh Nam gọi to: ','Cửa bị đập mạnh.'),
 ('Phanh!','Tài xế hét lớn: ','Chiếc xe va chạm.'),
 ('Phanh!','', ' Anh ấy quát. Một quyền oanh kích ra.'),
 ('Vèo!','Không có gì.',''),
 ('Phanh!','“Một quyền oanh kích ra.”\n',''),
 ('Phanh!','Một quyền oanh kích ra.\n\n',''),
 ('Phanh!','', '\n\nMột quyền oanh kích ra.'),
 ('Phanh!','Minh Nam nói.\n','Hai nắm đấm oanh kích ra.'),
 ('Oanh!','Nếu có người nói: ','Một quyền oanh kích ra.'),
])
def test_do_not_remove_speech(body,before,after):
    assert not contextual_effect(body,before,after)


def test_effect_is_lossless_not_a_speaker():
    s='Minh Nam một quyền trọng kích vào tường.\n“Phanh!”\nMinh Nam nói: “Được rồi.”'
    r=parse_story(s);assert ''.join(x.text for x in r)==s
    e=next(x for x in r if x.text=='“Phanh!”');assert content_type(e)=='effect' and e.speaker=='Hiệu ứng âm thanh'
    assert next(x for x in r if x.text=='“Được rồi.”').speaker=='Minh Nam'


def test_expand_registry_only_source_no_old_labels():
    r=build([('narration','Bạch Vân nói:'),('dialogue','“Đi.”')]);r[1].speaker='Tên Bịa'
    ix=CharacterIndex([],{'an nhiên':'An Nhiên'},include_anchors=False)
    w={1:Witness('Bạch Vân',0,len(r[0].text),r[0].text)}
    expanded,extra=expand_source_index(ix,w)
    assert extra=={'bạch vân':'Bạch Vân'} and expanded.mentions('An Nhiên, Bạch Vân, Tên Bịa')=={'An Nhiên','Bạch Vân'}
    assert ix.names=={'an nhiên':'An Nhiên'}
    assert not expand_source_index(ix,w,blocked={'bạch vân'})[1]


def registry_fixture(before,after='\n'):
    r=build([('narration',before),('dialogue','“Được rồi.”'),('narration',after)])
    ix=CharacterIndex([],{'an nhiên':'An Nhiên'},include_anchors=False)
    w={999:Witness('Bạch Vân',0,1,'x')}
    return r,ix,w


def test_registry_missing_named_clause():
    r,ix,w=registry_fixture('Trên lôi đài, Bạch Vân hai mắt nhắm lại, lạnh lùng nói:')
    out=recover_new_identity_tags(r,ix,w);assert out[1].actor=='Bạch Vân'
    assert r[1].speaker=='Bạch Vân' and r[1].review=='suggested'
    assert ''.join(x.text for x in r)[out[1].start:out[1].end]==out[1].quote

@pytest.mark.parametrize('before,after',[
 ('Nếu Bạch Vân nói:', '\n'),
 ('Bạch Vân nhìn An Nhiên nói:', '\n'),
 ('Bạch Vân đứng dậy, hắn nói:', '\n'),
 ('Bạch Vân lạnh lùng nói:', ' An Nhiên nói.'),
 ('Bạch Vân nghe An Nhiên nói:', '\n'),
])
def test_registry_rejects_conflicting_clauses(before,after):
    r,ix,w=registry_fixture(before,after);assert recover_new_identity_tags(r,ix,w)=={} and r[1].speaker==UNKNOWN


def test_registry_protects_old_roles():
    for review in ('confirmed','suggested'):
        r,ix,w=registry_fixture('Bạch Vân lạnh lùng nói:');r[1].speaker='An Nhiên';r[1].review=review
        assert not recover_new_identity_tags(r,ix,w);assert r[1].speaker=='An Nhiên'


def test_source_hints_are_literal_and_shared():
    from vnvoice.story_narrative_v2 import review
    r=build([('narration','Bạch Vân cười, nói:'),('dialogue','“Đi.”'),('narration','\nBạch Vân gật đầu.\n')])
    source=''.join(x.text for x in r);seen=[]
    def provider(e,m,p,verify=False):
        seen.append(p);return {'results':[]}
    _,stats=review(source,r,endpoint='x',model='x',probe=False,request=provider)
    assert len(seen)==2 and seen[0]==seen[1]
    h=seen[0]['source_role_hints'][0]
    assert h['target']==1 and h['candidate']=='Bạch Vân' and h['id']==0 and source[h['start']:h['end']]=='Bạch Vân cười, nói:'
    assert stats['source_role_hint_targets']==1
