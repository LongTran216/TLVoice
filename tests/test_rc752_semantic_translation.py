from dataclasses import replace
import pytest
from vnvoice.translation_quality import audit_translation
from vnvoice.video_tools import Cue

WARNING = 'Dấu số, tỷ lệ hoặc dấu phân cách giờ thay đổi; kiểm tra ngữ nghĩa'

def warnings(source, target):
    cue = Cue(0, 1000, source)
    return [w for issue in audit_translation([cue], [replace(cue, text=target)], 'zh', 'vi') for w in issue['warnings']]

@pytest.mark.parametrize('source,target', [
    ('温度−5度', 'Nhiệt độ 5 độ'),
    ('增长5%', 'Tăng 5'),
    ('增长5‰', 'Tăng 5%'),
    ('时间12:30', 'Lúc 12,30'),
    ('5%和10', '5 và 10%'),
    ('温度+5', 'Nhiệt độ -5'),
])
def test_marker_change(source, target):
    assert WARNING in warnings(source, target)

@pytest.mark.parametrize('source,target', [
    ('温度−５', 'Nhiệt độ -5'),
    ('增长５％', 'Tăng 5 %'),
    ('价格1.25', 'Giá 1,25'),
    ('范围5-10', 'Từ 5 đến 10'),
    ('时间12：30', 'Lúc 12:30'),
    ('5%和10', '10 và 5%'),
])
def test_equivalent_markers(source, target):
    assert WARNING not in warnings(source, target)
