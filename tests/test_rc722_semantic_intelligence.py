from dataclasses import replace
import pytest
from vnvoice.translation_quality import audit_translation, missing_terms
from vnvoice.video_tools import Cue


def warnings(source, target):
    cue = Cue(0, 1000, source)
    return [w for issue in audit_translation([cue], [replace(cue, text=target)], 'zh', 'vi') for w in issue['warnings']]


def test_new_digits_advisory():
    assert 'Bản dịch có chữ số mới; kiểm tra cách diễn đạt số' in warnings('三个', '3 cái')


def test_reordered_numbers_distinguished_from_missing():
    result = warnings('甲12乙34', 'B 34, A 12')
    assert 'Thứ tự chữ số thay đổi; kiểm tra ngữ cảnh' in result
    assert 'Số viết bằng chữ số thay đổi hoặc thiếu' not in result


def test_repeated_number_loss():
    assert 'Số viết bằng chữ số thay đổi hoặc thiếu' in warnings('12和12', '12')


def test_unicode_digits():
    assert not warnings('价格１２', 'Giá ١٢')


@pytest.mark.parametrize('target', ['anh ấy', 'bạn Anhn', 'bàn'])
def test_glossary_substring_not_evidence(target):
    assert missing_terms('安', target, {'安':'An'}) == [('安','An')]


def test_glossary_punctuation_and_unicode():
    assert not missing_terms('安', 'Chào, AN!', {'安':'An'})
    assert not missing_terms('安', 'Chào A\u0302n!', {'安':'Ân'})


def test_metadata_still_protected():
    c = Cue(0, 1000, '你好')
    with pytest.raises(ValueError):
        audit_translation([c], [replace(c, end_ms=2000, text='Xin chào')], 'zh', 'vi')
