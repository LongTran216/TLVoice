import pytest
from vnvoice.story_event_bridge import contextual_role_candidates
from vnvoice.story_scoring import rank
from vnvoice.story_unified import CharacterIndex

@pytest.fixture
def index():
    return CharacterIndex([],{'mã thống':'Mã Thống','la thiên':'La Thiên','y lam':'Y Lam'},include_anchors=False)

@pytest.mark.parametrize('lead,expected',[
    ('Hắn là quản sự tên là Mã Thống. Thấy La Thiên tỉnh lại, vẻ mặt hắn rất kinh ngạc, lầm bầm:', 'Mã Thống'),
    ('Hắn là quản sự tên là Mã Thống. Thấy La Thiên tỉnh lại, vẻ mặt nàng rất kinh ngạc, lầm bầm:', None),
    ('Hắn là quản sự tên là Mã Thống. Thấy La Thiên tỉnh lại, vẻ mặt hắn chưa bình tĩnh, lầm bầm:', None),
    ('Hắn là quản sự tên là Mã Thống. Thấy La Thiên tỉnh lại, vẻ mặt hắn và Y Lam kinh ngạc, lầm bầm:', None),
    ('Hắn là quản sự tên là Mã Thống. Thấy La Thiên tỉnh lại, vẻ mặt hắn kinh ngạc, định nói:', None),
])
def test_identity_role(lead,expected,index):
    assert rank(0,contextual_role_candidates(lead,'','Thật sao?',index)).proposal==expected

@pytest.mark.parametrize('after,expected',[('Chợt, La Thiên cân nhắc vài giây rồi lựa chọn','La Thiên'),('Mã Thống cân nhắc vài giây.',None),('La Thiên sẽ cân nhắc.',None),('La Thiên cân nhắc cùng Y Lam.',None)])
def test_body_role(after,expected,index):
    lead='La Thiên tim đập thình thịch, hưng phấn rối tinh rối mù, '
    assert rank(0,contextual_role_candidates(lead,after,'Ta hiểu rồi!',index)).proposal==expected
