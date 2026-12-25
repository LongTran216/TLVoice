"""A/B workflow replay using actual decoded media and user ASS time geometry.

No real ASR/VAD inference: ASS coordinates are an oracle for the masked short
cues, and a deterministic provider reproduces a known contextual failure mode
(context emits surrounding words in one segment, isolated core emits nothing).
This is not a WER, speech detection, or real-model speed benchmark.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import zipfile
from types import SimpleNamespace as S

ROOT=Path(__file__).resolve().parents[1]


def cues(path):
    def sample(t):
        h,m,s=t.split(':');return round((3600*int(h)+60*int(m)+float(s))*16000)
    result=[]
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('Dialogue:'):
            fields=line.split(',',9);a,b=map(sample,fields[1:3])
            text=re.sub(r'\{[^}]*\}','',fields[9]).replace('\\N',' ').strip()
            if text and 0<=a<b:result.append((a,b,text))
    return result


def worker(wav,ass,out):
    import numpy as np
    from vnvoice.pipeline_recovery import recover_selectively
    from vnvoice.speech_preprocessing import conservative_gain
    with wave.open(str(wav),'rb') as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(16000,2,1)
        total=f.getnframes();audio=np.frombuffer(f.readframes(total),dtype='<i2').astype(np.float32)/32768
    data=[c for c in cues(ass) if c[1]<=total]
    # Hold out only non-overlapping short reference rows. Long cues remain
    # unchanged; we do not assert ASS text matches the video's spoken language.
    held=[c for c in data if 1920<=c[1]-c[0]<9600 and not any(d is not c and c[0]<d[1] and d[0]<c[1] for d in data)]
    def row(a,b,t,words=()):
        return S(start=a,end=b,text=t,avg_logprob=-.2,no_speech_prob=.08,compression_ratio=1.,words=list(words))
    old=[row(a/16000,b/16000,t) for a,b,t in data if (a,b,t) not in held]
    options={}
    def key(x):return hashlib.sha256(memoryview(np.ascontiguousarray(x)).cast('B')).digest()
    # Source-coordinate matching for the replay, not speech decoding. Only
    # isolated padded-context cases are included, to avoid changing the oracle
    # when the candidate groups adjacent cores.
    held=[c for c in held if all(c is d or abs(c[0]-d[0])>48000 for d in held)]
    old=[row(a/16000,b/16000,t) for a,b,t in data if (a,b,t) not in held]
    for a,b,t in held:
        lo=max(0,a-9600);hi=min(total,b+9600);l=(a-lo)/16000;h=(b-lo)/16000
        if l<.2 or (hi-lo)/16000-h<.2:raise ValueError('Fixture requires contextual neighbors')
        tokens=t.split();start=l+(h-l)*.1;end=h-(h-l)*.1
        words=[S(word='trước',start=l-.2,end=l-.1,probability=.96)]
        for i,token in enumerate(tokens):
            words.append(S(word=' '+token,start=start+(end-start)*i/len(tokens),end=start+(end-start)*(i+1)/len(tokens),probability=.96))
        words.append(S(word=' sau',start=h+.1,end=h+.2,probability=.96))
        hypothesis=row(words[0].start,words[-1].end,''.join(w.word for w in words),words)
        signal=audio[lo:hi]
        if not np.any(audio[a:b]):raise ValueError('Fixture short core is digital silence')
        options[key(signal)]=[hypothesis];options[key(conservative_gain(signal))]=[hypothesis]
    class Replay:
        def __init__(self):self.calls=[]
        def transcribe(self,signal,**kw):
            self.calls.append({'samples':len(signal),'beam':kw['beam_size']})
            return iter(options.get(key(signal),[])),None
    m=Replay();pending=[];started=time.perf_counter()
    new,r=recover_selectively(m,wav,old,'vi',total/16000,{'beam_size':3},[(a,b) for a,b,t in data],
        high_recall=True,adaptive_gaps=True,pending=pending)
    elapsed=time.perf_counter()-started
    added=[v for v in new if not any(v is o for o in old)]
    matched=sum(any(a/16000<=v.start<v.end<=b/16000+1e-9 and v.text.strip()==t for v in added) for a,b,t in held)
    assert all(any(o is n for n in new) for o in old)
    assert not any(v.start<o.end and o.start<v.end for v in added for o in old)
    result=dict(duration_seconds=total/16000,pcm_sha256=hashlib.sha256(Path(wav).read_bytes()).hexdigest(),
        reference_rows=len(data),masked_short_rows=len(held),matched_replay_rows=matched,added=len(added),
        preserved_existing_rows=len(old),inference_calls=len(m.calls),decoded_seconds=r['decoded_seconds'],
        unresolved=len(r['unresolved']),workflow_seconds=elapsed,short_context={k:v for k,v in r.items() if k.startswith('short_context_')},
        per_core_ms=[[(a/16),(b/16)] for a,b,t in held],call_shapes=m.calls,
        coverage_delta=r.get('coverage_delta'))
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')


def main():
    p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('ass');p.add_argument('baseline_zip')
    p.add_argument('--output',required=True);p.add_argument('--ffmpeg',default='ffmpeg');p.add_argument('--worker',action='store_true')
    a=p.parse_args()
    if a.worker:return worker(a.video,a.ass,a.output)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);wav=d/'audio.wav';base=d/'baseline'
        subprocess.run([a.ffmpeg,'-hide_banner','-loglevel','error','-y','-i',a.video,'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(wav)],check=True)
        with zipfile.ZipFile(a.baseline_zip) as z:
            for i in z.infolist():
                if i.filename.startswith('VNVoice/src/') and not i.is_dir():
                    if not (base/i.filename).resolve().is_relative_to(base.resolve()):raise ValueError('Unsafe ZIP')
                    z.extract(i,base)
        report=dict(note='Actual media decoded to mono PCM. ASS geometry and scripted contextual responses only; no real VAD or ASR inference, no WER claim. ASS synchronization with video is not independently verified.')
        for label,root in [('baseline',base/'VNVoice'),('candidate',ROOT)]:
            out=d/(label+'.json');env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1')
            subprocess.run([sys.executable,str(Path(__file__).resolve()),str(wav),str(Path(a.ass).resolve()),'-','--output',str(out),'--worker'],env=env,cwd=root,check=True)
            report[label]=json.loads(out.read_text(encoding='utf-8'))
        Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
