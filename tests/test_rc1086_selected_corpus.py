from pathlib import Path
import sys
from types import SimpleNamespace as S
import json
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from benchmark_rc1086_selected_corpus import evaluate,manifest_cases

def test_cer_chinese_and_cross_boundary():
    result=evaluate([(0,1000,'你好'),(1000,2000,'再见')],[S(start_ms=0,end_ms=900,text='你好！'),S(start_ms=900,end_ms=1700,text='再见')],'zh')
    assert result['exact_targets']==1 and result['cer']==.5 and result['wer'] is None
    assert len(result['unexpected_proposals'])==1 and result['targets_with_proposals']==1

def test_vietnamese_accent_preserved():
    assert evaluate([(0,1000,'tôi')],[S(start_ms=1,end_ms=999,text='toi')],'vi')['cer']>0

def test_manifest_overlap_rejected(tmp_path):
    fixture=Path(__file__).resolve().parents[1]/'tests/media/rc52/narration.wav'
    path=tmp_path/'manifest.json'
    path.write_text(json.dumps([dict(id='x',language='en',audio=str(fixture),regions=[dict(start_ms=0,end_ms=800,text='a'),dict(start_ms=700,end_ms=1100,text='b')])]))
    with pytest.raises(ValueError,match='overlapping'):manifest_cases(path)
