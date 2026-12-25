"""Run in a validated CPU runtime."""
import argparse, json, os, time, sys, threading
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ace-root',required=True,type=Path)
    ap.add_argument('--output',required=True,type=Path)
    ap.add_argument('--threads',type=int,default=4)
    ap.add_argument('--duration',type=int,choices=(15,30),default=15)
    ap.add_argument('--song',action='store_true')
    ap.add_argument('--caption',default=''); ap.add_argument('--lyrics',default='')
    a=ap.parse_args(); root=a.ace_root.resolve(); out=a.output.resolve()
    if not (root/'acestep').is_dir():ap.error('ACE-Step repository not found')
    out.mkdir(parents=True,exist_ok=True)
    os.environ.update(CUDA_VISIBLE_DEVICES='',ACESTEP_INIT_LLM='false',OMP_NUM_THREADS=str(max(1,a.threads)),MKL_NUM_THREADS=str(max(1,a.threads)))
    sys.path.insert(0,str(root)); os.chdir(root)
    report={'device':'cpu','duration_requested':a.duration,'song':a.song,'threads':a.threads,'status':'started','peak_rss_bytes':None}
    report_path=out/'benchmark.json'
    def save():report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    save(); start=time.perf_counter(); done=threading.Event(); monitor=None
    try:
        import psutil
        vm=psutil.virtual_memory(); report['available_ram_before']=vm.available
        if vm.available<8*1024**3:raise RuntimeError('Require at least 8 GiB available RAM for this experimental run; close other apps.')
        def sample():
            proc=psutil.Process()
            while not done.is_set():
                rss=proc.memory_info().rss
                report['peak_rss_bytes']=max(report['peak_rss_bytes'] or 0,rss)
                done.wait(.25)
        monitor=threading.Thread(target=sample,daemon=True);monitor.start()
        import torch
        if torch.version.cuda is not None or getattr(torch.version,"hip",None):raise RuntimeError("CPU-only PyTorch required")
        torch.set_num_threads(max(1,a.threads))
        from acestep.handler import AceStepHandler
        from acestep.llm_inference import LLMHandler
        from acestep.inference import GenerationParams,GenerationConfig,generate_music
        handler=AceStepHandler(); lm=LLMHandler()
        initialized=handler.initialize_service(project_root=str(root),config_path='acestep-v15-turbo',device='cpu')
        report['initialization_result']=str(initialized); report['load_seconds']=time.perf_counter()-start
        params=GenerationParams(task_type='text2music',caption=a.caption or ('Vietnamese acoustic ballad, soft piano and strings, gentle melody' if a.song else 'Calm cinematic instrumental piano and soft strings'),lyrics=(a.lyrics or '[Verse]\nNắng mai qua ô cửa\nGió mang theo lời ca') if a.song else '[Instrumental]',duration=a.duration,bpm=80,thinking=False,inference_steps=8, instrumental=not a.song, vocal_language='vi' if a.song else 'unknown')
        cfg=GenerationConfig(batch_size=1,use_random_seed=False,seeds=[42],audio_format='wav')
        t=time.perf_counter(); result=generate_music(handler,lm,params,cfg,save_dir=str(out)); report['generation_seconds']=time.perf_counter()-t
        if not result.success:raise RuntimeError(str(result.error))
        import soundfile as sf
        report['audio']=[]
        for item in result.audios:
            path=Path(item['path']); info=sf.info(str(path)); report['audio'].append({'path':str(path),'seconds':info.duration,'sample_rate':info.samplerate,'channels':info.channels,'rtf':report['generation_seconds']/info.duration if info.duration else None})
        if not report['audio']:raise RuntimeError('No audio produced')
        report['status']='generated_needs_listening'
    except BaseException as exc:
        report['status']='failed';report['error']=str(exc);raise
    finally:
        done.set()
        if monitor:monitor.join(timeout=1)
        report['total_seconds']=time.perf_counter()-start;save()
if __name__=='__main__':main()
