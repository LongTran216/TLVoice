from vnvoice.story_semantic import semantic_review, probe_models
from vnvoice.character_director import Segment
from threading import Event
import pytest

def sample():
    parts=['Lan nói: ', '“Chào.”',' ', '“Thật sao?”',' Lan hỏi. ', '“Được chứ?”',' Lan đáp.']
    rows=[]; a=0
    for i,t in enumerate(parts):
        dialogue=i in (1,3,5); speaker='Lan' if i==1 else 'Chưa xác định' if dialogue else 'Người kể chuyện'
        rows.append(Segment(a,a+len(t),t,'dialogue' if dialogue else 'narration',speaker,'rule' if i==1 or not dialogue else 'unknown','suggested' if dialogue else 'confirmed'));a+=len(t)
    return ''.join(parts),rows

def run(results,**kwargs):
    text,rows=sample()
    def request(e,m,p):
        assert len(p['items'])==2
        return {'results':results}
    out,stats=semantic_review(text,rows,endpoint='x',model='x',batch_size=2,budget=1,request=request,**kwargs)
    assert ''.join(r.text for r in out)==text and rows[3].speaker=='Chưa xác định'
    return out,stats

def reply(i):return {'item_id':i,'speaker_id':0,'evidence':'Lan đáp.'}

def test_batch_out_of_order():
    out,s=run([reply(1),reply(0)])
    assert s['calls']==1 and s['submitted']==2 and s['accepted']==1 and out[3].speaker=='Chưa xác định' and out[5].speaker=='Lan'

def test_duplicate_rejected():
    out,s=run([reply(0),reply(0),reply(1)])
    assert s['accepted']==1 and s['rejected']==1 and out[3].speaker=='Chưa xác định'

def test_missing_invalid_id():
    out,s=run([reply(True),reply(9)])
    assert s['accepted']==0 and s['rejected']==2

def test_wrong_evidence():
    out,s=run([dict(reply(0),evidence='Lan không tồn tại'),reply(1)])
    assert s['accepted']==1 and out[3].speaker=='Chưa xác định'

def test_probe_remote():
    with pytest.raises(ValueError):probe_models('http://example.com:8080/v1/chat/completions')

def test_probe_local():
    import json,threading
    from http.server import HTTPServer,BaseHTTPRequestHandler
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            assert self.path=='/v1/models'
            self.send_response(200);self.end_headers();self.wfile.write(json.dumps({'data':[{'id':'model-a'},{'id':'model-a'},{'id':123}]}).encode())
    server=HTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try: assert probe_models(f'http://127.0.0.1:{server.server_port}/v1/chat/completions')==['model-a']
    finally: server.shutdown();server.server_close();thread.join()
