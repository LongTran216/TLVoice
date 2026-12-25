from vnvoice.speech_verification import compare_transcript, select_quality_retries


def test_low_cer_repeat_is_reviewed():
    text = 'Tôi đang đi qua đường rồi về nhà để nghỉ ngơi sau một ngày dài làm việc rất mệt mỏi và bận rộn.'
    row = compare_transcript(text, text.replace('đi qua', 'đi qua đi qua'))
    assert row['cer'] < .15
    assert row['review'] and 'unexpected_repetition' in row['review_reasons']


def test_intentional_repetition_not_flagged():
    row = compare_transcript('Đi đi đi! Chúng ta về nhà.', 'đi đi đi chúng ta về nhà')
    assert not row['review']


def test_net_deficit_below_cer_threshold():
    row = compare_transcript('abcdefghijklmnopqrstuvwx','abcdefghijklmnopqrstu')
    assert row['cer'] == .125 and row['review']
    assert 'net_deficit' in row['review_reasons']


def test_priority_bounded_and_stale():
    rows = [dict(cer=.2, review=True) for _ in range(20)]
    rows += [dict(cer=.12, review=True, review_reasons=['unexpected_repetition']),
             dict(cer=1., review=True, review_reasons=['empty_transcript'],retry='stale evidence; kept current'),
             dict(cer=1., review=True, review_reasons=['empty_transcript'])]
    chosen = select_quality_retries(rows)
    assert len(chosen)==20 and 20 in chosen and 22 in chosen and 21 not in chosen
    assert rows[21]['retry']=='stale evidence; kept current'


def test_large_cer_still_beats_small_repeat():
    rows = [dict(cer=.8,review=True) for _ in range(20)]
    rows.append(dict(cer=.03,review=True,review_reasons=['unexpected_repetition']))
    assert select_quality_retries(rows)==list(range(20))
