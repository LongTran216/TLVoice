import pytest
from vnvoice.recognition_performance import EvidenceCache, ctc_window_key
from vnvoice.timecode_intelligence import select_ctc_regions
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('bad', [(100,1100),(100,120),(100.5,300),(True,300)])
def test_invalid_not_cached(tmp_path,bad):
    key=ctc_window_key(0,16000,'你好')
    c=EvidenceCache(tmp_path,'ctc',{})
    assert c.run(key,lambda:bad)==bad
    assert not list(tmp_path.glob('*.json'))
    assert c.run(key,lambda:(100,300))==(100,300)
    assert EvidenceCache(tmp_path,'ctc',{}).run(key,lambda:pytest.fail('cache miss'))==(100,300)

def test_old_invalid_cache_replaced(tmp_path):
    from vnvoice.asr_checkpoint import _checksum
    import json, hashlib
    key=ctc_window_key(0,16000,'你好'); h=hashlib.sha256(json.dumps(key,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    data=dict(schema=1,key=h,value=[100,1100]); data['checksum']=_checksum(data)
    (tmp_path/f'evidence-ctc-{h}.json').write_text(json.dumps(data))
    assert EvidenceCache(tmp_path,'ctc',{}).run(key,lambda:(100,300))==(100,300)

def test_selection_report():
    cues=[Cue(i*2000,i*2000+1000,'你好') for i in range(6)]
    r={}; selected,n=select_ctc_regions(cues,cues,timing_review=range(6),per_minute=4,selection_report=r)
    assert selected=={0,1,2,3} and n==2 and r['rate_deferred']==[4,5]
    assert r['ranked']==list(range(6))
