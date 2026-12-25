from vnvoice import video_ocr as v
from vnvoice.video_tools import Cue

def test_repeated_pairs_and_exact(monkeypatch):
    old=v.SequenceMatcher; calls=[]
    def count(*a,**kw):
        calls.append(1); return old(*a,**kw)
    monkeypatch.setattr(v,'SequenceMatcher',count)
    rows=[]; speech=[]
    for i in range(100):
        rows.append(dict(start_ms=i*1000,end_ms=i*1000+900,text='hello world',review=False))
        speech.append(Cue(i*1000,i*1000+900,'hello world' if i%2 else 'hello worlx'))
    out,links=v.hybrid_match(rows,speech)
    assert len(links)==100 and len(calls)==1
    assert all(c.text=='hello world' for c in out)

def test_length_guard_and_ambiguity():
    rows=[dict(start_ms=0,end_ms=1000,text='hello world',review=False)]
    assert v.hybrid_match(rows,[Cue(0,1000,'hey')])[1]=={}
    assert v.hybrid_match(rows*2,[Cue(0,1000,'hello world')])[1]=={}
