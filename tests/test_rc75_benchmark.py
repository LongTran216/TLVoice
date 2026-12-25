import pytest
from vnvoice.speech_benchmark import evaluate

def clip():
    turn=dict(start_ms=0,end_ms=1000,speaker='A')
    return dict(id='one',language='vi',duration_ms=2000,reference=dict(text='xin chào',turns=[turn]),predictions={'RC74':dict(text='xin',turns=[],elapsed_seconds=4),'RC75':dict(text='xin chào',turns=[turn],elapsed_seconds=3,peak_rss_mib=50)})

def test_compare():
    result=evaluate([clip()])['versions']; assert result['RC74']['wer']==.5; assert result['RC74']['der']==1; assert result['RC75']['cer']==0; assert result['RC75']['rtf']==1.5

def test_chinese():
    c=clip(); c['language']='zh'; assert evaluate([c])['versions']['RC74']['wer'] is None

def test_same_clips():
    c=clip(); d=clip(); d['id']='two'; del d['predictions']['RC75']
    with pytest.raises(ValueError): evaluate([c,d])

def test_outside():
    c=clip(); c['reference']['turns'][0]['end_ms']=3000
    with pytest.raises(ValueError): evaluate([c])

def test_silent_false_alarm():
    c=clip(); c['reference']['turns']=[]; c['reference']['text']=''; result=evaluate([c])['versions']['RC75']; assert result['der'] is None; assert result['false_alarm_ms']==1000; assert result['char_errors']>0
