"""Compare actual HY-MT scheduling with deterministic mock inference, not model speed."""
import argparse
import hashlib
import json
import os
from dataclasses import asdict
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]


def run(root):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import hymt_translation as mt
    from vnvoice.video_tools import Cue
    phrases={'你好':'Xin chào','再见':'Tạm biệt','谢谢':'Cảm ơn','请坐':'Mời ngồi',
             '等等':'Đợi một chút','走吧':'Đi thôi','没事':'Không sao','好的':'Được rồi',
             '小心':'Cẩn thận','快来':'Mau tới đây'}
    source=[Cue(i*1000,(i+1)*1000,t,speaker='A',x=100+i,y=200,karaoke=bool(i%2))
            for i,t in enumerate(list(phrases)*12)]
    calls=[]
    class Identity:
        def __init__(self,*args): self.key='benchmark-mock'
        def check(self): pass
    class Session:
        def __init__(self,cancel): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def ensure_started(self): return self
        def request(self,fn,*args):return fn(*args)
    def api(path,body,timeout):
        prompt=body['messages'][0]['content']; text=prompt.split('\n\n',1)[1]; calls.append(prompt)
        return {'choices':[{'finish_reason':'stop','message':{'content':phrases[text]}}]}
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'LOCALAPPDATA':tmp}), patch.object(mt,'Identity',Identity), patch.object(mt,'Session',Session), patch.object(mt.runtime,'api',api):
        t=perf_counter(); out=mt.translate_cues(source,'zh','vi',reuse_completed=True); elapsed=perf_counter()-t
    assert [c.text for c in out]==[phrases[c.text] for c in source]
    for a,b in zip(source,out):
        x,y=asdict(a),asdict(b);x.pop('text');y.pop('text');assert x==y
    return {'rows':len(source),'unique_source':len(phrases),'provider_calls':len(calls),'seconds':elapsed,
            'sha256':hashlib.sha256(json.dumps([asdict(c) for c in out],ensure_ascii=False,sort_keys=True).encode()).hexdigest(), 'mock_model':True}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path);p.add_argument('--source-root',type=Path);p.add_argument('--output',type=Path);args=p.parse_args()
    if args.source_root:
        print(json.dumps(run(args.source_root.resolve())));return
    result={'current':run(ROOT)}
    if args.baseline:
        raw=subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--source-root',str(args.baseline.resolve())],text=True,encoding='utf-8',env=dict(os.environ,PYTHONUTF8='1'))
        result['baseline']=json.loads(raw);assert result['baseline']['sha256']==result['current']['sha256']
    text=json.dumps(result,indent=2);print(text)
    if args.output:args.output.write_text(text+'\n',encoding='utf-8')

if __name__=='__main__':main()
