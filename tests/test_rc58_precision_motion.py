from types import SimpleNamespace as S
from vnvoice.precision_asr import word_bounds, split_word_segments
from vnvoice.ocr_timing import refine_rows
from vnvoice.preferences import load_preferences, save_preferences


def test_partial_unlabelled_words_do_not_shift_cue():
    seg=S(start=1.,end=3.,text='hello',words=[S(start=1.5,end=2.),S(start=9.,end=10.)])
    assert word_bounds(seg)==(1.,3.)


def test_regressing_word_end_is_not_trusted():
    seg=S(start=1.,end=3.,text='a b',words=[S(start=1.2,end=2.9,word='a'),S(start=1.5,end=2.,word=' b')])
    assert word_bounds(seg)==(1.,3.)


def test_complete_words_still_refine():
    seg=S(start=1.,end=3.,text='a b',words=[S(start=1.2,end=1.8,word='a'),S(start=1.8,end=2.8,word=' b')])
    assert word_bounds(seg)==(1.2,2.8)


def test_negative_word_does_not_split():
    seg=S(start=0.,end=2.,text='a b',words=[S(start=-.1,end=.3,word='a'),S(start=1.,end=2.,word=' b')])
    assert list(split_word_segments([seg]))==[seg]


def test_ocr_single_observation_not_enough():
    row=dict(start_ms=500,end_ms=1000,text='a')
    def reader(start,length,rate):
        yield 0,'',.99
        yield 1,'a',.99
    result,stats=refine_rows([row],1.,4,reader)
    assert result==[row] and stats['unresolved']==1


def test_ocr_annotations_are_independent():
    row=dict(start_ms=500,end_ms=1000,text='a',timing_refined=['end_ms'])
    def reader(start,length,rate):
        for i in range(round(length*rate)):
            yield i,'a' if start+i/rate>=.42 else '',.99
    result,stats=refine_rows([row],1.,4,reader)
    assert stats['refined']==1 and row['timing_refined']==['end_ms']
    assert result[0]['timing_refined']==['end_ms','start_ms']


def test_retired_motion_setting_is_ignored(tmp_path):
    path=tmp_path/'prefs.json'
    path.write_text('{"ui_motion": true}')
    p=load_preferences(path)
    assert 'ui_motion' not in p
    save_preferences(p,path)
    assert 'ui_motion' not in path.read_text()
