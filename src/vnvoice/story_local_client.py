"""Loopback-only managed text service client, independent of runtime lifecycle."""
import json
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

ENDPOINT="http://127.0.0.1:8080"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Local AI redirect denied")

def api(path, data=None, timeout=3):
    req=Request(ENDPOINT+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=timeout) as f:return json.loads(f.read(1024*1024))
