"""RC1077/RC1078 real synthetic PCM, mocked ASR/VAD engine, isolated process replay."""
from pathlib import Path
import argparse,json,os,shutil,subprocess,sys,tempfile,time,wave
from types import SimpleNamespace as S
from unittest.mock import patch
from contextlib import ExitStack
ROOT=Path(__file__).resolve().parents[1]

def probe(root):
    sys.path.insert(0,str(root/'src'))
    import numpy as np
    from vnvoice import __version__,subtitle_ai,model_manager,decoded_audio_cache,speech_map_cache,speech_first,dialogue_recovery,adaptive_asr,asr_recovery
    from vnvoice.recognition_workspace import run_profiled
    from vnvoice.video_tools import Cue
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);source=t/'audio.wav';model=t/'model';model.mkdir();(model/'model.bin').write_bytes(b'mock-model')
        # 45 s PCM, known ASR 1–2 s plus several residual speech-like islands.
        pcm=np.zeros(45*16000,dtype='<i2')
        for sec in (1,8,20,34):pcm[sec*16000:(sec+1)*16000]=1000
        with wave.open(str(source),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(pcm.tobytes())
        counts=dict(primary=0,retry=0,gap=0,rescan=0,vad=0)
        orig_scan=dialogue_recovery.scan_gaps_pcm
        def gate(x,threshold):
            counts['vad']+=1
            active=np.asarray(x)!=0;edges=np.flatnonzero(np.diff(np.r_[False,active,False].astype(np.int8)))
            return list(zip(edges[::2],edges[1::2]))
        def rescan(*args,**kw):
            counts['rescan']+=1;return orig_scan(*args,gate=gate,**kw)
        def primary(*a,**kw):
            counts['primary']+=1
            return [S(start=1.,end=2.,text='xin chào',avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[])],'vi'
        def retry(m,w,r,*a,**kw):
            counts['retry']+=1;kw['report'].update(deferred=0,budget_denied=0);return r
        def gap(m,w,r,*a,**kw):
            counts['gap']+=1;kw['report'].update(status='checked',deferred=0,unresolved=0,budget_denied=0);return r
        def prepare(src,dst,**kw):shutil.copyfile(src,dst);return {}
        class Engine:pass
        traces=[]
        with ExitStack() as stack:
            for mod,name,val in [(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model)}),
                (decoded_audio_cache,'prepare_audio',prepare),(speech_map_cache,'scan_cached',lambda *a,**kw: ([(16000,32000)],len(pcm))),
                (speech_first,'transcribe',primary),(dialogue_recovery,'scan_gaps_pcm',rescan),(adaptive_asr,'retry_segments',retry),(asr_recovery,'recover_gaps',gap)]:
                stack.enter_context(patch.object(mod,name,val))
            stack.enter_context(patch.dict(sys.modules,{'faster_whisper':S(WhisperModel=Engine)}))
            if __version__.endswith('rc1078'):
                import vnvoice.recognition_rescan_cache as rc
                stack.enter_context(patch.object(rc,'runtime_identity',return_value=['mock-vad-runtime']))
            for label,enabled in [('cold',True),('warm',True),('changed_scope',False)]:
                before=dict(counts);coverage={};start=time.perf_counter()
                result=run_profiled(subtitle_ai.transcribe_video,(str(source),),dict(language='vi',recognition_mode='speech_first',alignment_mode='fast',rescan_gaps=enabled,checkpoint_dir=t/'cache',coverage_out=coverage),t/'report')
                traces.append(dict(case=label,calls={k:counts[k]-before[k] for k in counts},seconds=time.perf_counter()-start,
                    rows=[(c.start_ms,c.end_ms,c.text) for c in result],speech_spans=coverage.get('speech_spans'),
                    gap_checkpoint=coverage.get('recognition_performance',{}).get('gap_recovery',{}).get('checkpoint_hit',0),
                    rescan_cache=coverage.get('recognition_performance',{}).get('automatic_gap_vad_cache',{}),
                    outcome=coverage.get('recognition_outcome')))
        return dict(version=__version__,traces=traces,pcm_seconds=45,counts=counts)

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=90))
    b,c=child(baseline),child(candidate)
    old,new=b['traces'],c['traces']
    gates=dict(rows_parity=all(x['rows']==y['rows'] for x,y in zip(old,new)),
      evidence_parity=all(x['speech_spans']==y['speech_spans'] for x,y in zip(old,new)),
      cold_vad_parity=old[0]['calls']['vad']==new[0]['calls']['vad']>0,
      warm_vad_avoided=old[1]['calls']['vad']>0 and new[1]['calls']['vad']==0 and new[1]['rescan_cache'].get('status')=='hit',
      primary_checkpoint_reused=all(x['calls']['primary']==0 for x in new[1:]),
      exact_aggregate_reused=new[1]['gap_checkpoint']==1,
      changed_scope_revalidated=old[2]['gap_checkpoint']==1 and new[2]['gap_checkpoint']==0 and new[2]['calls']['gap']==1,
      no_false_completion=all(x['outcome'] and x['outcome']['outcome']!='completed' for x in new))
    return dict(schema=1,scope='Synthetic 45s PCM, deterministic mocked primary/retry/recovery and VAD; real orchestrator/cache; not measured model quality.',baseline_version=b['version'],candidate_version=c['version'],baseline=b,candidate=c,gates=gates,passed=all(gates.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        if not a.baseline or not a.output:p.error('--baseline and --output required')
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
