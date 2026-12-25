import pytest
from vnvoice.character_director import Segment, parse_story
from vnvoice.story_turn_memory import enrich_turn_memory
from vnvoice.recovery_policy import split_long_targets, context_groups

def rows(gap, first='“Ta hiểu rồi.”', speaker='Chưa xác định', method='unknown', review='pending', next_speaker='Trương Phàm'):
    return [Segment(0,len(first),first,'dialogue',speaker,method,review),Segment(len(first),len(first)+len(gap),gap,'narration'),Segment(len(first)+len(gap),len(first)+len(gap)+3,'“A”','dialogue',next_speaker,'rule','suggested')]
@pytest.mark.parametrize('tag',['nói tiếp','tiếp tục nói'])
def test_continuation(tag):
    r=rows(f' Trương Phàm {tag}: ');enrich_turn_memory(r,{})
    assert r[0].speaker=='Trương Phàm' and r[0].review=='suggested'
@pytest.mark.parametrize('gap',[' Trương Phàm tiếp lời:', ' Trương Phàm lại nói:', '\n\nTrương Phàm nói tiếp:',' Trương Phàm nói:',' Trương Phàm không nói tiếp:',' Người kia nói tiếp:',' Trương Phàm nhìn Dương Linh rồi nói tiếp:'])
def test_no_guess(gap):
    r=rows(gap);enrich_turn_memory(r,{})
    assert r[0].speaker=='Chưa xác định'
def test_question_manual_and_conflict():
    for r in [rows(' Trương Phàm nói tiếp:',first='“Ai?”'),rows(' Trương Phàm nói tiếp:',method='conflict'),rows(' Trương Phàm nói tiếp:',speaker='Dương Linh',method='manual',review='confirmed'),rows(' Trương Phàm nói tiếp:',next_speaker='Dương Linh')]:
        before=r[0].speaker;enrich_turn_memory(r,{});assert r[0].speaker==before
@pytest.mark.parametrize('length',[100,25000,25001,50001,120000])
def test_split(length):
    targets=split_long_targets([(0,length)])
    assert targets[0][0]==0 and targets[-1][1]==length
    assert sum(b-a for a,b in targets)==length
    assert all(0<b-a<=25000 for a,b in targets)
    assert all(hi-lo<=25000 for lo,hi,_ in context_groups(targets,length,1200))
@pytest.mark.parametrize('tag',['mím môi, nói.','cười rạng rỡ, đáp lại.','ngẩng đầu, nói một cách thản nhiên.','nhướng mày, hỏi.','từ tốn nói.','chắp tay sau lưng, thản nhiên nói.'])
def test_post_action(tag):
    r=rows('\nTrương Phàm '+tag);enrich_turn_memory(r,{})
    assert r[0].speaker=='Trương Phàm'
@pytest.mark.parametrize('tag',['nhướng mày, hỏi:','mím môi, Dương Linh nói.','không nói.','mím môi.','nói không nên lời.'])
def test_post_reject(tag):
    r=rows('\nTrương Phàm '+tag);enrich_turn_memory(r,{})
    assert r[0].speaker=='Chưa xác định'

def test_long_pcm_recovery(tmp_path):
    import wave
    import numpy as np
    from test_rc356_deep_recall import Model, row
    from vnvoice.deep_gap_recovery import recover_residual
    path=tmp_path/'long.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(16000*50,1200,dtype='<i2').tobytes())
    model=Model([[row(1,2,'第一句')],[row(1,2,'第二句')]])
    with wave.open(str(path),'rb') as f:
        out=recover_residual(model,f,[(0,50000)],[],'zh',{'beam_size':3,'patience':1},mode='balanced')
    assert len(model.calls)==2 and all(n<=400000 for n,_ in model.calls)
    assert [(r.start_ms,r.end_ms) for r in out]==[(1000,2000),(26000,27000)]
    assert out.deep_report['audio_seconds']==50
