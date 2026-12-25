from dataclasses import replace
from vnvoice.contextual_translation import context_rows
from vnvoice.translation_quality import audit_translation
from vnvoice.video_tools import Cue


def test_exact_history_prioritized_over_recent_generic_example():
    cues = [Cue(i*1000,(i+1)*1000,'generic',speaker='A') for i in range(15)]
    cues[0] = replace(cues[0],text='repeat')
    cues[14] = replace(cues[14],text='repeat')
    cues[13] = replace(cues[13],speaker='B',text='new B utterance')
    cues[2] = replace(cues[2],speaker='B')
    rows = context_rows(cues,[13,14],{i:str(i) for i in range(13)})
    assert [r['id'] for r in rows['speaker_examples']] == [0,2]


def test_repeat_other_speaker_not_preferred_and_bound():
    cues = [Cue(i*1000,(i+1)*1000,'repeat',speaker='B') for i in range(15)]
    cues[14] = replace(cues[14],speaker='A')
    cues[5] = replace(cues[5],speaker='A',text='generic')
    assert [r['id'] for r in context_rows(cues,[14],{i:str(i) for i in range(14)})['speaker_examples']] == [5]


def test_locale_variants_audited_consistently():
    c = Cue(0,1000,'你好')
    assert 'Còn chữ Hán' in audit_translation([c],[c],'zh-CN','VI_vn')[0]['warnings']
    v = replace(c,text='Xin chào')
    assert audit_translation([v],[v],'vi','vi-VN') == []


def test_exact_examples_unique_and_bounded():
    cues = [Cue(i*1000,(i+1)*1000,str(i%3),speaker='A') for i in range(15)]
    rows = context_rows(cues,[12,13,14],{i:str(i) for i in range(12)})['speaker_examples']
    assert len(rows)==2 and len({r['source'] for r in rows})==2
