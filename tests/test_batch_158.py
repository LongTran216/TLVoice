from vnvoice.batch_production import create_batch, run_batch
from vnvoice.autonomous import Production
import threading

def test_isolation_resume(tmp_path):
    a=tmp_path/'a.mp4'; a.write_bytes(b'a'); b=tmp_path/'b.mp4'
    p=tmp_path/'batch.json'; create_batch(p,[Production(str(b),str(tmp_path)),Production(str(a),str(tmp_path))])
    def runner(c,**kw): return c.source
    assert run_batch(p,runner=runner)['failed']==1
    b.write_bytes(b'b')
    assert run_batch(p,runner=runner)['completed']==2

def test_cancel(tmp_path):
    p=tmp_path/'batch.json'; create_batch(p,[Production('missing',str(tmp_path))]); e=threading.Event(); e.set()
    assert run_batch(p,cancel=e)['queued']==1
