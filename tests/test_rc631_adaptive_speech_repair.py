from contextlib import nullcontext
from types import SimpleNamespace
import wave
from pathlib import Path
import pytest
from vnvoice.adaptive_speech_repair import repair_parts, repair_plan
from vnvoice.speech_verification import compare_transcript, retry_reviewed_chunks
from vnvoice.dubbing_quality import review_dubbing

TEXT = 'Chúng ta cần kiểm tra đầy đủ tất cả thông tin trước khi quyết định; sau đó hãy tiếp tục công việc theo kế hoạch đã được thống nhất hôm nay.'
ROW = dict(cer=.4, review=True, review_reasons=['net_deficit'])

def test_exact_split_and_budget():
    parts = repair_parts(TEXT, ROW)
    assert len(parts)==2 and ''.join(parts)==TEXT
    assert repair_parts(TEXT.replace(';', ','), ROW)==(TEXT.replace(';', ','),)
    for n in (1,10,19,20):
        plan=repair_plan([TEXT]*n,[ROW]*n,range(n))
        assert sum(map(len,plan.values()))<=20
        assert sum(map(len,plan.values()))==min(2*n,20)

@pytest.mark.parametrize('mode',['narration','dubbing'])
def test_adaptive_repair_integration(tmp_path, monkeypatch, mode):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    def wav(p,n):
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,24000,0,'NONE','')); f.writeframes(b'\x00\x10'*n)
    p=tmp_path/'old.wav'; wav(p,24000)
    old=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(TEXT,TEXT[:50]))])
    new=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(TEXT,TEXT))])
    calls=[]
    def synth(t,q,**kw):
        calls.append(t); wav(q,6000)
    def review(*args,**kw): return new
    if mode=='narration':
        report=retry_reviewed_chunks([TEXT],[p],old,synthesize=synth,acceptable=lambda q:True,reviewer=review)
        output=p
    else:
        reports=iter([old,new]); out,report=review_dubbing([SimpleNamespace(text=TEXT)],[p],['v'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=lambda *a,**kw:next(reports)); output=out[0]
    assert len(calls)==2 and ''.join(calls)==TEXT
    assert report['chunks'][0]['retry']=='accepted' and report['chunks'][0]['retry_strategy']=='clauses'
    with wave.open(str(output),'rb') as f: assert f.getnframes()==12000
    assert not list(tmp_path.glob('tts-clause-repair-*'))
