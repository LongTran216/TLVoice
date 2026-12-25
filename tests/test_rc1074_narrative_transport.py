from urllib.error import URLError, HTTPError
from test_rc1066_narrative_v2 import fixture, run, provider

def test_transport_failure_defers_and_resume(tmp_path):
    r=fixture(); opts=dict(checkpoint=tmp_path/'ck.db',cache_identity='test',batch_size=1,skip_empty_verification=True,budget=10)
    calls=[]
    def failing(e,m,p,verify=False):
        calls.append(verify)
        if verify:raise URLError('offline')
        return provider(e,m,p,verify)
    out,s=run(r,failing,**opts)
    assert out==r and calls==[False,True]
    assert s['service_request_failures']==1 and s['service_deferred_targets']==2 and s['remaining_targets']==2
    out,s=run(r,provider,**opts)
    assert s['cached_calls']==1 and s['calls']==3 and s['verified_agreements']==2 and not s['failed']

def test_permanent_http_failure_not_misclassified():
    def failing(*a,**kw):raise HTTPError('http://localhost',400,'bad request',{},None)
    r=fixture();out,s=run(r,failing,skip_empty_verification=True,batch_size=1)
    assert out==r and s['failed'] and s['service_request_failures']==0 and s['calls']==1
