from itertools import product
from vnvoice import speech_verification as sv
from vnvoice.subtitle_benchmark import edit_distance
from vnvoice.adaptive_speech_repair import repair_plan


def test_exact_cer_reduction():
    values=[''.join(x) for n in range(6) for x in product('ab', repeat=n)]
    for a in values:
        for b in values:
            assert edit_distance(*sv.differing_core(a,b)) == edit_distance(a,b)


def test_cer_localized(monkeypatch):
    calls=[]
    def count(a,b):
        calls.append((a,b)); return edit_distance(a,b)
    monkeypatch.setattr(sv,'edit_distance',count)
    a='x'*600+'abc'+'y'*600
    b='x'*600+'bca'+'y'*600
    assert sv.compare_transcript(a,b)['cer']==2/1203
    assert calls==[('abc','bca')]


def test_repeat_no_new_repeats_skips_reference(monkeypatch):
    original=sv.adjacent_repeat_profile; calls=[]
    def count(t):
        calls.append(t); return original(t)
    monkeypatch.setattr(sv,'adjacent_repeat_profile',count)
    assert not sv.repeat_regression('xin chào bạn','xin xin bạn','xin chào anh')
    assert calls==['xin chào anh']


def test_spare_calls_follow_content_priority():
    text='a'*65+'; '+'b'*65
    rows=[dict(cer=.30, review=True, review_reasons=['net_deficit']),dict(cer=.27, review=True, review_reasons=['unexpected_repetition'])]
    plan=repair_plan([text,text],rows,[0,1],limit=3)
    assert len(plan[0])==1 and len(plan[1])==2
    assert ''.join(plan[1])==text
