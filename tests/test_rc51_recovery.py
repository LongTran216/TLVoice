import io,json
from urllib.error import HTTPError
from vnvoice import subtitle_ai as ai, gemini_adaptive as ga

def test_timeout_retry(monkeypatch):
    calls=[]
    def open_(*a,**k):
        calls.append(1)
        if len(calls)==1: raise TimeoutError('read')
        return io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'OK'}]}}]}).encode())
    monkeypatch.setattr(ai,'urlopen',open_)
    assert ai._gemini_generate({},'key','gemini-2.5-flash',sleeper=lambda _:None)=='OK'
    assert len(calls)==2

def test_discovery_retry(monkeypatch):
    calls=[]
    def open_(*a,**k):
        calls.append(1)
        if len(calls)==1: raise HTTPError('url',503,'unavailable',{},None)
        return io.BytesIO(json.dumps({'models':[{'name':'models/gemini-test','supportedGenerationMethods':['generateContent']}]}).encode())
    monkeypatch.setattr(ga,'urlopen',open_)
    monkeypatch.setattr(ga.time,'sleep',lambda _:None)
    assert ga.discover_models('key')[0]['name']=='gemini-test'
    assert len(calls)==2
