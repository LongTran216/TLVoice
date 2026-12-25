"""Direct finite descriptor evidence, independent of old predicted roles."""
import pytest
from vnvoice.character_director import parse_story, Segment, story_review_indices
from vnvoice.story_dynamic_identity import (source_descriptor_evidence,resolve_source_descriptors,is_provisional)
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.story_narrative_v2 import review


def build(*parts):
    rows=[];start=0
    for text in parts:
        kind='dialogue' if text.startswith('“') else 'narration'
        rows.append(Segment(start,start+len(text),text,kind,UNKNOWN if kind=='dialogue' else 'Người kể chuyện','unknown' if kind=='dialogue' else 'rule','pending' if kind=='dialogue' else 'confirmed'));start+=len(text)
    return rows


def idx(rows):return CharacterIndex(rows,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False)

@pytest.mark.parametrize('clause,desc',[
    ('Cô gái áo trắng giậm mạnh chân phải, tức giận nói: ','Cô gái áo trắng'),
    ('Cô gái áo trắng hừ hừ nhìn chằm chằm La Thiên, hai tay chống nạnh nói: ','Cô gái áo trắng'),
    ('Thiếu niên mi tâm vui vẻ, lập tức ôm quyền nói: ','Thiếu niên'),
    ('Cô gái áo đen nói: ','Cô gái áo đen'),
    ('Cũng đúng lúc này, nam tử đưa tin lại nói: ','Nam tử đưa tin'),
    ('Chỉ thấy một thiếu niên tuấn lãng đang giận dữ trùng thiên chạy vội tới, trường kiếm trong tay hóa ra mấy đóa kiếm hoa, phẫn nộ quát: ','Thiếu niên tuấn lãng'),
])
def test_finite_descriptor(clause,desc):
    r=build(clause,'“Đi đi!”');e=resolve_source_descriptors(r,idx(r))[1]
    assert r[1].speaker.startswith(desc+' [') and r[1].review=='suggested'
    assert e.quote in r[e.evidence_row].text
    assert e.anchor>=r[e.evidence_row].start
    assert story_review_indices(r,'provisional')==[1]

@pytest.mark.parametrize('before,after',[
    ('Cô gái áo trắng định nói: ',''),
    ('Sau đó, cô gái áo trắng nhìn La Thiên nói: ',''),
    ('Cô gái áo trắng nghe La Thiên nói: ',''),
    ('La Thiên nhìn cô gái áo trắng, tức giận nói: ',''),
    ('Cô gái áo trắng nhìn La Thiên, La Thiên quát: ',''),
    ('Cô gái áo trắng giậm mạnh chân phải, tức giận nói: ',' Nha hoàn đáp.'),
    ('Cô gái áo trắng giậm mạnh chân phải, tức giận nói: ',' La Thiên đáp.'),
    ('Hai cô gái áo trắng nói: ',''),
    ('Người Đàn Ông nói: ',''),
    ('Nếu cô gái áo trắng nói: ',''),
])
def test_no_invented_owner(before,after):
    r=build(before,'“Đi đi!”',after);assert not resolve_source_descriptors(r,idx(r));assert r[1].speaker==UNKNOWN


def test_explicit_later_name_resolves_earlier_descriptor():
    r=build('Chỉ thấy một thiếu niên tuấn lãng đang chạy tới, phẫn nộ quát: ','“Đi đi!”','\nThiếu niên tuấn lãng tên là La Lâm. La Lâm đứng dậy.')
    assert resolve_source_descriptors(r,idx(r));assert r[1].speaker=='La Lâm' and r[1].method=='context-source-descriptor-name'

@pytest.mark.parametrize('barrier',['\n***\n','\nMột thiếu niên khác bước vào.\n','\nMột thiếu niên tuấn lãng đi đến.\n'])
def test_name_does_not_cross_barrier(barrier):
    r=build('Chỉ thấy một thiếu niên tuấn lãng đang chạy tới, phẫn nộ quát: ','“Đi đi!”',barrier+'Thiếu niên tuấn lãng tên là La Lâm. La Lâm đứng dậy.')
    resolve_source_descriptors(r,idx(r));assert is_provisional(r[1].speaker)


def test_distinct_descriptor_anchors_not_merged():
    r=build('Cô gái áo đen nói: ','“Đi đi!”','\nCô gái áo đen nói: ','“Đừng!”');resolve_source_descriptors(r,idx(r));assert is_provisional(r[1].speaker) and is_provisional(r[3].speaker) and r[1].speaker!=r[3].speaker


def test_manual_and_conflicts_protected():
    r=build('Cô gái áo đen nói: ','“Đi đi!”');r[1].speaker='La Lâm';r[1].review='confirmed';r[1].method='manual';assert not resolve_source_descriptors(r,idx(r));assert r[1].speaker=='La Lâm'
    r[1].speaker=UNKNOWN;r[1].review='pending';r[1].method='conflict';assert not resolve_source_descriptors(r,idx(r));assert r[1].method=='conflict'


def test_pipeline_provisional_is_still_ai_target():
    s='Cô gái áo trắng giậm mạnh chân phải, tức giận nói: “Đi đi!”';rows=parse_story(s);i=next(i for i,r in enumerate(rows) if r.kind=='dialogue');assert is_provisional(rows[i].speaker)
    seen=[]
    def request(e,m,p,**kwargs):
        seen.append(p)
        return {'results':[]}
    out,stats=review(s,rows,endpoint='mock',model='mock',probe=False,request=request)
    assert stats['eligible']==1 and stats['completed_targets']==1 and out[i].speaker==rows[i].speaker
    assert all(any(x['target']==i for x in p.get('anonymous_candidates',[])) for p in seen)
    assert ''.join(r.text for r in out)==s
