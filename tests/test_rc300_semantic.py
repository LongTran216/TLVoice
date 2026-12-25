import pytest
from vnvoice.character_director import Segment
from vnvoice.story_semantic import semantic_review, local_request

def fixture():
    a='Lan nói: “Chào.”'; b=' “Thật sao?”'; c=' Lan đáp.'
    text=a+b+c
    rows=[Segment(0,9,a[:9],'narration','Người kể chuyện','rule','confirmed'),Segment(9,len(a),a[9:],'dialogue','Lan','rule','suggested'),Segment(len(a),len(a)+1,' ','narration','Người kể chuyện','rule','confirmed'),Segment(len(a)+1,len(a+b),b[1:],'dialogue','Chưa xác định','unknown','pending'),Segment(len(a+b),len(text),c,'narration','Người kể chuyện','rule','confirmed')]
    return text,rows

def run(reply,**kw):
    text,rows=fixture()
    result,stats=semantic_review(text,rows,endpoint='x',model='x',request=lambda *a:reply,**kw)
    assert ''.join(r.text for r in result)==text
    assert rows[3].speaker=='Chưa xác định'
    return result,stats

def test_valid():
    rows,stats=run({'speaker_id':0,'evidence':'Lan đáp.'})
    assert rows[3].speaker=='Lan' and rows[3].review=='suggested' and stats['accepted']==1

@pytest.mark.parametrize('reply',[{'speaker_id':True,'evidence':'Lan đáp.'},{'speaker_id':2,'evidence':'Lan đáp.'},{'speaker_id':0,'evidence':'Lan không có ở đây'},{'speaker_id':0,'evidence':'Thật sao?'},{'speaker_id':0,'evidence':'Lan nói: “Chào.”'},None])
def test_rejected(reply):
    assert run(reply)[1]['accepted']==0

def test_budget():
    assert run({},budget=0)[1]['calls']==0

def test_failure():
    text,rows=fixture()
    def fail(*a):raise OSError('offline')
    out,stats=semantic_review(text,rows,endpoint='x',model='x',request=fail)
    assert stats['failed'] and out==rows

@pytest.mark.parametrize('url',['https://example.com/v1/chat/completions','http://127.0.0.1:80@evil.com/v1/chat/completions','http://127.0.0.1:8080/other'])
def test_remote_blocked(url):
    with pytest.raises(ValueError):local_request(url,'m',{})

def test_cancel():
    from threading import Event
    e=Event();e.set()
    with pytest.raises(InterruptedError):run({},cancel=e)

def test_loopback_http(monkeypatch):
    import json, threading
    from http.server import HTTPServer, BaseHTTPRequestHandler
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert body['model']=='local-test'
            self.send_response(200);self.end_headers()
            self.wfile.write(json.dumps({'choices':[{'message':{'content':json.dumps({'speaker_id':0,'evidence':'Lan đáp.'})}}]}).encode())
    server=HTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        monkeypatch.setenv('HTTP_PROXY','http://127.0.0.1:1')
        text,rows=fixture()
        out,stats=semantic_review(text,rows,endpoint=f'http://127.0.0.1:{server.server_port}/v1/chat/completions',model='local-test')
        assert stats['accepted']==1 and out[3].speaker=='Lan'
    finally:
        server.shutdown();server.server_close();thread.join()

def test_confirmed_and_conflict_preserved():
    text,rows=fixture()
    for mode in ('confirmed','conflict'):
        rows[3].review='confirmed' if mode=='confirmed' else 'pending'
        rows[3].method=mode
        out,stats=semantic_review(text,rows,endpoint='x',model='x',request=lambda *a:pytest.fail('unexpected call'))
        assert out==rows and stats['calls']==0
