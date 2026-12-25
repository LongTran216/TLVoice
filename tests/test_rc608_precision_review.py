import pytest
from vnvoice import tts_precision_benchmark as b

def reports():
    return [dict(rows=[dict(case=0,repeat=0,file='01_01.wav')]) for _ in range(2)]

def test_shared_review(tmp_path):
    def reviewer(texts,paths):
        assert texts == [b.TEXT_SUITE[0]]*2
        assert paths == [str(tmp_path/p/'01_01.wav') for p in ('fp32','int8')]
        return dict(model='small',inference_calls=2,chunks=[dict(chunk=i+1,expected=t,observed='test',cer=i*.2) for i,t in enumerate(texts)])
    r=b.verify_pairs(tmp_path,reports(),reviewer)
    assert r['int8_worse_pairs']==1 and r['int8_mean_cer']==.2 and not r['quality_approved']

@pytest.mark.parametrize('bad',['order','nan','text','length'])
def test_invalid_review(tmp_path,bad):
    def reviewer(texts,paths):
        rows=[dict(chunk=i+1,expected=t,observed='test',cer=0) for i,t in enumerate(texts)]
        if bad=='order': rows.reverse()
        if bad=='nan': rows[0]['cer']=float('nan')
        if bad=='text': rows[0]['expected']='wrong'
        if bad=='length': rows.pop()
        return dict(model='small',chunks=rows)
    with pytest.raises(ValueError): b.verify_pairs(tmp_path,reports(),reviewer)

def test_bad_path(tmp_path):
    r=reports();r[0]['rows'][0]['file']='../bad.wav'
    with pytest.raises(ValueError): b.verify_pairs(tmp_path,r,lambda *a:None)

def test_unpaired_cases(tmp_path):
    r=reports();r[1]['rows'][0].update(case=1,file='01_02.wav')
    with pytest.raises(ValueError,match='Unpaired'): b.verify_pairs(tmp_path,r,lambda *a:None)
