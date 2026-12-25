from vnvoice.fusion_review import fuse
from vnvoice.video_tools import Cue
from vnvoice.adaptive_asr import suspicious
from types import SimpleNamespace


def test_conflict_preserves_both_sources():
    speech=[Cue(100,1000,'我和谢氏太子爷有过一段校园恋情',speaker='A')]
    rows=[dict(start_ms=0,end_ms=1100,text='我和谢氏太子区有过一段校园恋情',review=False)]
    a,report=fuse(rows,speech)
    assert a==speech and report['comparisons'][0]['review']
    b,report=fuse(rows,speech,preference='visual')
    assert b[0].text==rows[0]['text'] and b[0].start_ms==0
    assert report['comparisons'][0]['speech_text']==speech[0].text


def test_ambiguous_and_unmatched():
    speech=[Cue(0,1000,'hello world'),Cue(0,1000,'hello world'),Cue(3000,4000,'other')]
    rows=[dict(start_ms=0,end_ms=1000,text='hello world',review=False)]
    _,r=fuse(rows,speech)
    assert all(p['ambiguous'] and p['review'] for p in r['comparisons'])
    assert r['unmatched_speech']==[2]


def test_numeric_conflict():
    _,r=fuse([dict(start_ms=0,end_ms=1000,text='价格是100元',review=False)],[Cue(0,1000,'价格是200元')])
    assert r['comparisons'][0]['numeric_conflict']


def test_asr_uncertainty():
    assert suspicious(SimpleNamespace(avg_logprob=float('nan')))
    assert suspicious(SimpleNamespace(avg_logprob=-.7,no_speech_prob=.8))
    assert not suspicious(SimpleNamespace(avg_logprob=-.2,no_speech_prob=.1))


def test_ocr_json_windows_sharing_retry(tmp_path,monkeypatch):
    from vnvoice import video_ocr
    import json
    real=video_ocr.os.replace
    calls=[]
    def replace(src,dst):
        calls.append(1)
        if len(calls)<3:
            exc=PermissionError('sharing violation');exc.winerror=32;raise exc
        return real(src,dst)
    monkeypatch.setattr(video_ocr.os,'replace',replace)
    path=tmp_path/'checkpoint.json'
    video_ocr.atomic_json(path,{'x':1})
    assert len(calls)==3 and json.loads(path.read_text())=={'x':1}
    assert list(tmp_path.iterdir())==[path]
