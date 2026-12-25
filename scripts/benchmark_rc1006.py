"""Compare a synthetic chapter on disk against the original RC1005 archive."""
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import json,statistics,sys,time,wave,zipfile,types
from vnvoice import studio_sessions as current


def synth(text,output,**kwargs):
    n=500+int(text)
    with wave.open(str(output),'wb') as w:
        w.setparams((1,2,24000,0,'NONE',''))
        w.writeframes((n.to_bytes(2,'little')+(-n).to_bytes(2,'little',signed=True))*1200)


def benchmark(module,count):
    runs=[]
    for _ in range(3):
        turns=[module.Turn('A',str(i),'__default__') for i in range(count)]
        with TemporaryDirectory() as root,patch.object(module,'synthesize_long',synth):
            before=time.perf_counter()
            r=module.render_session(turns,root)
            middle=time.perf_counter()
            module.render_session(turns,root)
            end=time.perf_counter()
            with wave.open(r['wav']) as f:
                assert f.getnframes()==count*2400
                payload=f.readframes(f.getnframes())
            runs.append(((middle-before)*1000,(end-middle)*1000))
    return payload,dict(first_ms=round(statistics.median(x[0] for x in runs),2),
                        resume_ms=round(statistics.median(x[1] for x in runs),2))


if __name__=='__main__':
    original=types.ModuleType('vnvoice.studio_sessions_rc1005')
    original.__package__='vnvoice'
    sys.modules[original.__name__]=original
    with zipfile.ZipFile(sys.argv[1]) as z:
        code=z.read('VNVoice/src/vnvoice/studio_sessions.py')
    exec(compile(code,'rc1005','exec'),vars(original))
    report=[]
    for count in (100,500):
        a,old=benchmark(original,count)
        b,new=benchmark(current,count)
        assert a==b
        report.append(dict(lines=count,rc1005=old,rc1006=new))
    print(json.dumps(report,indent=2))
