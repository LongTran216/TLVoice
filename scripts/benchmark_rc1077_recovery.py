"""Isolated RC1076/RC1077 recovery benchmark. Synthetic geometry and real PCM with mocked VAD."""
from pathlib import Path
import argparse,json,os,random,statistics,subprocess,sys,time,tracemalloc,tempfile,wave,hashlib
from audit_rc1075_architecture import inventory
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import __version__
    from vnvoice.subtitle_completion import completion_status,CompletionRun
    from vnvoice.video_tools import Cue
    from vnvoice.recovery_stop import balanced_attempt_complete
    from vnvoice.dialogue_recovery import scan_gaps_pcm
    from types import SimpleNamespace as S
    import numpy as np
    rng=random.Random(1077)
    def geometry(n):
        return ([(i*1800,i*1800+1000) for i in range(n)],
                [Cue(i*1800+30,i*1800+rng.randint(400,970),'câu thử') for i in range(n) if i%3])
    spans,cues=geometry(25000)
    samples=[]
    for _ in range(9):
        t=time.perf_counter();s=completion_status(spans,cues);samples.append(time.perf_counter()-t)
    tracemalloc.start();s=completion_status(spans,cues);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    digest=hashlib.sha256(json.dumps([s['gaps'],s['total_ms'],s['missing_ms']]).encode()).hexdigest()
    # Select the same targets with a confirmed and a deferred batch, renewing.
    short=[(0,1000),(2000,3000),(4000,5000),(6000,7000)]
    run=CompletionRun(max_target_ms=1000);trace=[]
    for complete in (True,False):
        trace.append(run.plan(short,[],7000))
        run.record_result(S(recovery_attempt_complete=complete))
    trace.append(run.renew().plan(short,[],7000))
    cross=CompletionRun();cross.plan(short,[],7000)
    cross.record_result(S(recovery_attempt_complete=True),unresolved=[Cue(900,2200,'x')])
    gate=lambda d: balanced_attempt_complete('balanced',[(0,1000)],[(0,1000)],{'deferred':0},d)
    checks=dict(normal=gate({'deferred':0}),deferred=gate({'deferred':0,'conflict_verification':{'deferred':1}}),
                decode_error=gate({'deferred':0,'conflict_verification':{'deferred':0,'examples':[{'status':'decode_error'}]}}))
    # Actual 16-kHz PCM, no inference model: deterministic energy detector.
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.wav';pcm=np.zeros(16000*6,dtype=np.int16)
        pcm[16000:32000]=1000;pcm[48000:64000]=1500
        with wave.open(str(p),'wb') as f:f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(pcm.tobytes())
        def vad(x,threshold):
            active=np.asarray(x)!=0
            edges=np.flatnonzero(np.diff(np.r_[False,active,False].astype(np.int8)))
            return list(zip(edges[::2],edges[1::2]))
        audio=scan_gaps_pcm(p,[Cue(1000,2000,'known')],gate=vad)
    tiny=completion_status([(0,1000)],[Cue(40,960,'speech')])
    return dict(version=__version__,geometry=dict(count=len(spans),cue_count=len(cues),digest=digest,median_ms=statistics.median(samples)*1000,peak_python_bytes=peak,short_missing_ms=s.get('short_missing_ms'),gaps=len(s['gaps'])),
                schedule=trace,crossing=cross.confirmed_attempted,gate=checks,tiny=tiny,pcm={k:audio[k] for k in ('speech_spans','vad_calls','scanned_samples','pcm_read_samples')})

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate)
    def metrics(root):
        x=inventory(root);return dict(modules=x['modules'],edges=x['edge_count'],cycles=len(x['cyclic_groups']),mainwindow_methods=len(x['mainwindow_methods']),main_direct_imports=len(x['edges']['main']))
    old,new=metrics(baseline),metrics(candidate)
    gates=dict(geometry_parity=b['geometry']['digest']==c['geometry']['digest'],bounded_schedule_parity=b['schedule']==c['schedule'],
      pcm_scan_parity=b['pcm']==c['pcm'],normal_attempt_parity=b['gate']['normal'] and c['gate']['normal'],
      deferred_conflict_fixed=b['gate']['deferred'] and not c['gate']['deferred'],
      decode_error_fixed=b['gate']['decode_error'] and not c['gate']['decode_error'],
      crossing_scope_fixed=not b['crossing'] and c['crossing']==[[4000,5000],[6000,7000]],
      short_gap_visible=c['tiny'].get('short_missing_ms')==80 and c['tiny'].get('raw_missing_ms')==80,
      controller_extracted=old['mainwindow_methods']-new['mainwindow_methods']==19)
    return dict(schema=1,scope='Synthetic subtitle geometry, real synthetic PCM with deterministic VAD; not model quality, Windows UI or RSS benchmark.',baseline_version=b['version'],candidate_version=c['version'],baseline_architecture=old,candidate_architecture=new,baseline=b,candidate=c,gates=gates,passed=all(gates.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        d=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');print(d['gates']);sys.exit(0 if d['passed'] else 1)
