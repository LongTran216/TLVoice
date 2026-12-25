from vnvoice import story_semantic as s
from urllib.error import URLError, HTTPError
import pytest
from threading import Event

@pytest.mark.parametrize('error',[URLError(ConnectionRefusedError(10061,'refused')), TimeoutError(), ValueError(), KeyError('data'), HTTPError('http://127.0.0.1',404,'missing',{},None)])
def test_unavailable(monkeypatch,error):
    def fail(*a,**k):raise error
    monkeypatch.setattr(s,'probe_models',fail)
    r=s.service_status('x');assert not r['ready'] and r['models']==[] and r['message']

def test_missing_model_preserves(monkeypatch):
    monkeypatch.setattr(s,'probe_models',lambda *a,**k:['other'])
    rows=[object()];out,stats=s.checked_semantic_review('',rows,endpoint='x',model='missing')
    assert out==rows and stats['failed'] and stats['calls']==0

def test_cancel(monkeypatch):
    e=Event();e.set()
    with pytest.raises(InterruptedError):s.service_status('http://127.0.0.1:8080/v1/chat/completions',cancel=e)

def test_empty_models(monkeypatch):
    monkeypatch.setattr(s,'probe_models',lambda *a,**k:[])
    assert not s.service_status('x')['ready']

def test_ready(monkeypatch):
    monkeypatch.setattr(s,'probe_models',lambda *a,**k:['model'])
    assert s.service_status('x')['ready']

def test_real_refused_connection():
    import socket
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
        result=s.service_status(f'http://127.0.0.1:{port}/v1/chat/completions')
        assert not result['ready'] and 'Không kết nối' in result['message']
