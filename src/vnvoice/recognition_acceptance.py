"""RC153: reproducible, offline recognition acceptance on human-labelled clips."""
import argparse
import hashlib
import json
import math
import platform
import os
import threading
import time
from pathlib import Path
from contextlib import contextmanager
from . import __version__


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


@contextmanager
def measure():
    """Sample process-tree RSS (not exact peak); CPU time for parent process."""
    import psutil
    p = psutil.Process()
    stop = threading.Event()
    result = {'sampled_peak_tree_rss_mib': None, 'sampled_min_system_available_mib': None, 'sampled_peak_system_used_percent': None, 'samples': 0}
    def sample():
        try:
            total = p.memory_info().rss
            for child in p.children(recursive=True):
                try: total += child.memory_info().rss
                except psutil.Error: pass
            result['sampled_peak_tree_rss_mib'] = max(result['sampled_peak_tree_rss_mib'] or 0, total/2**20)
            mem = psutil.virtual_memory()
            available = mem.available/2**20
            previous = result['sampled_min_system_available_mib']
            result['sampled_min_system_available_mib'] = available if previous is None else min(previous, available)
            result['sampled_peak_system_used_percent'] = max(result['sampled_peak_system_used_percent'] or 0, mem.percent)
            result['samples'] += 1
        except psutil.Error: pass
    def loop():
        while not stop.wait(.25): sample()
    sample()
    t = threading.Thread(target=loop, daemon=True)
    start = time.perf_counter(); cpu = time.process_time(); t.start()
    try: yield result
    finally:
        stop.set(); t.join(); sample()
        elapsed=time.perf_counter()-start
        cpu_seconds=time.process_time()-cpu
        result.update(elapsed_seconds=elapsed, parent_cpu_seconds=cpu_seconds, parent_mean_cpu_cores=cpu_seconds/elapsed if elapsed>0 else None)


def evaluate_run(source, reference, output, options, *, method='asr', roi=None, ocr_language='chi_sim+eng', ocr_profile='adaptive', ocr_engine='tesseract', workspace_policy=False):
    from .video_tools import read_subtitles, write_srt, probe_media_duration_ms
    from .subtitle_benchmark import compare
    from .autonomous import atomic_json
    from .model_manager import inspect_model
    from .runtime_diagnostics import configure_ffmpeg
    configure_ffmpeg()
    source, reference, output = map(Path, (source, reference, output))
    if output.exists(): raise FileExistsError('Chọn thư mục kết quả mới để tránh trộn benchmark')
    if method not in ('asr','ocr','hybrid'): raise ValueError('Phương pháp không hợp lệ')
    if method != 'asr' and (roi is None or len(roi)!=4 or any(not math.isfinite(x) or x<0 or x>1 for x in roi) or min(roi[2:])<=0 or roi[0]+roi[2]>1 or roi[1]+roi[3]>1):
        raise ValueError('Cần ROI phụ đề hợp lệ x,y,w,h theo tỷ lệ')
    allowed={'language','model_size','recognition_mode','beam_size','sensitivity','alignment_mode','gap_recovery','gap_verifier','audio_enhancement','glossary','rescan_gaps'}
    if set(options)-allowed: raise ValueError('Tùy chọn benchmark không hỗ trợ')
    options=dict(options)
    if ocr_engine not in ('tesseract','rapid'): raise ValueError('OCR engine không hợp lệ')
    # Optional cold execution of the same mode policy as the RC152 GUI;
    # excludes user dialogs, persistent checkpoints and manual review.
    recover_missing=method=='hybrid' and options.get('recognition_mode')!='fast'
    refine_timing=ocr_profile!='fast'
    if workspace_policy and method!='ocr':
        from .recognition_workspace import normalize_options, hybrid_policy
        options=normalize_options(dict(model_size='small', recognition_mode='adaptive',
                                       gap_recovery=True, audio_enhancement='off') | options)
        if method=='hybrid':
            policy=hybrid_policy(options['recognition_mode'])
            ocr_profile='foreground' if ocr_profile=='foreground' and policy['profile']=='smart_hybrid' else policy['profile'];refine_timing=policy['refine_timing'];recover_missing=policy['recover_missing']
    ref=read_subtitles(reference)
    duration=probe_media_duration_ms(str(source))
    if duration<=0 or not ref or any(c.end_ms>duration+50 for c in ref): raise ValueError('Phụ đề chuẩn hoặc thời lượng nguồn không hợp lệ')
    identity={'source_sha256':sha256(source),'reference_sha256':sha256(reference),'duration_ms':duration}
    model=None
    if method!='ocr':
        model=inspect_model(options.get('model_size','small'))
        if not model['ready']: raise RuntimeError('Model chưa sẵn sàng: '+str(model['path']))
    ocr_dir=None
    ocr_weights=None
    if method!='asr' and ocr_engine=='rapid':
        from .rapid_setup import check_local
        ocr_dir=check_local()
        ocr_weights={str(p.relative_to(ocr_dir)):sha256(p) for p in sorted(ocr_dir.rglob('*')) if p.is_file()}
    # Fingerprint the actual primary Whisper weights, outside measured inference.
    weights = {str(p.relative_to(model['path'])): sha256(p) for p in sorted(Path(model['path']).rglob('*')) if p.is_file()} if model else None
    from importlib.metadata import version, PackageNotFoundError
    packages = {}
    for package in ('faster-whisper','ctranslate2','onnxruntime','sherpa-onnx','numpy','pytesseract','psutil','rapidocr','opencv-python','Pillow'):
        try: packages[package] = version(package)
        except PackageNotFoundError: packages[package] = None
    import psutil
    from .runtime_diagnostics import find_executable
    import subprocess
    tools={}
    for name in ('ffmpeg','ffprobe','tesseract'):
        exe=find_executable(name)
        if exe:
            try:
                proc=subprocess.run([str(exe), '--version' if name=='tesseract' else '-version'],capture_output=True,text=True,errors='replace',timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                tools[name]=proc.stdout.splitlines()[0] if proc.returncode==0 and proc.stdout else None
            except (OSError,subprocess.TimeoutExpired): tools[name]=None
        else: tools[name]=None
    output.mkdir(parents=True,exist_ok=False)
    report=dict(schema=1,version=__version__,identity=identity,config=dict(method=method,options=options,roi=roi,ocr_language=ocr_language,ocr_profile=ocr_profile,ocr_engine=ocr_engine,workspace_policy=workspace_policy,refine_timing=refine_timing,recover_missing=recover_missing),environment=dict(platform=platform.platform(),python=platform.python_version(),processor=platform.processor(),machine=platform.machine(),cpu_count=os.cpu_count(),physical_cpu_count=psutil.cpu_count(logical=False),system_ram_bytes=psutil.virtual_memory().total,packages=packages,tool_versions=tools),primary_weights=weights,ocr_weights=ocr_weights,model_path=str(model['path']) if model else None,cache_policy='disabled; fresh process recommended',status='running')
    atomic_json(output/'report.json',report)
    evidence={}
    try:
        with measure() as telemetry:
            if method=='asr':
                from .subtitle_ai import transcribe_video
                cues=transcribe_video(str(source),**options,coverage_out=evidence)
            else:
                from .video_ocr import recognize_visual
                result=recognize_visual(str(source),hybrid=method=='hybrid',asr_options=dict(options,coverage_out=evidence),fractions=tuple(roi),language=ocr_language,profile=ocr_profile,engine=ocr_engine,model_dir=str(ocr_dir) if ocr_dir else None,refine_timing=refine_timing,fusion_preference='reconstruct' if method=='hybrid' else None,fusion_report=str(output/'fusion.json') if method=='hybrid' else None,recover_missing=recover_missing)
                cues=result['cues']; evidence['visual_performance']=result.get('performance'); evidence['ocr_timing']=result.get('timing_refinement'); evidence['ocr_samples']=result.get('samples'); evidence['ocr_calls']=result.get('calls'); evidence['dynamic_scan']=result.get('dynamic_scan')
        if model and weights != {str(p.relative_to(model['path'])): sha256(p) for p in sorted(Path(model['path']).rglob('*')) if p.is_file()}: raise RuntimeError('Model đã thay đổi')
        if ocr_dir and ocr_weights != {str(p.relative_to(ocr_dir)):sha256(p) for p in sorted(ocr_dir.rglob('*')) if p.is_file()}: raise RuntimeError('Model OCR đã thay đổi')
        if sha256(source)!=identity['source_sha256'] or sha256(reference)!=identity['reference_sha256']: raise RuntimeError('Nguồn hoặc phụ đề chuẩn đã thay đổi')
        from .stage_profiler import summarize
        evidence['stage_profile']=summarize(telemetry['elapsed_seconds'],evidence.get('recognition_performance'),evidence.get('visual_performance'))
        write_srt(cues,output/'prediction.srt')
        from .recognition_benchmark_metrics import evaluate as recognition_diagnostics
        metrics=compare(ref,cues)
        metrics['recognition_diagnostics']=recognition_diagnostics(ref,cues,options.get('language'))
        report.update(status='completed',metrics=metrics,telemetry=dict(telemetry,rtf=telemetry['elapsed_seconds']/(duration/1000)),evidence=evidence)
    except BaseException as exc:
        report.update(status='cancelled' if isinstance(exc,(KeyboardInterrupt,InterruptedError)) else 'failed',error=str(exc),telemetry=locals().get('telemetry',{}),evidence=evidence); atomic_json(output/'report.json',report); raise
    atomic_json(output/'report.json',report)
    return report


def _finite_metric(value, name, *, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f'Benchmark không hợp lệ: {name}')
    return value


def validate_comparison_metrics(report):
    """Reject invalid measurements instead of treating them as quality evidence."""
    m, t = report['metrics'], report['telemetry']
    _finite_metric(m['cer'], 'cer')
    for key in ('missed_ms', 'extra_ms'):
        _finite_metric(m['coverage'][key], key)
    matched = m['boundaries']['matched']
    if type(matched) is not int or matched < 0:
        raise ValueError('Benchmark không hợp lệ: matched')
    ids = m['boundaries'].get('matched_reference_ids')
    if ids is not None:
        import re
        if not isinstance(ids, list) or len(ids) != matched or any(not isinstance(x, str) or re.fullmatch('[0-9a-f]{64}', x) is None for x in ids) or len(set(ids)) != matched:
            raise ValueError('Benchmark không hợp lệ: matched_reference_ids')
    for side in ('onset', 'offset'):
        boundary = m['boundaries'][side]
        if boundary:
            _finite_metric(boundary['p95_absolute_ms'], side)
    for key in ('elapsed_seconds', 'rtf'):
        _finite_metric(t[key], key, positive=True)
    if t.get('sampled_peak_tree_rss_mib') is not None:
        _finite_metric(t['sampled_peak_tree_rss_mib'], 'sampled_peak_tree_rss_mib')


def compare_runs(base, candidate, *, compare_batch=False, compare_foreground=False):
    """Do not compare different sources, settings or incomplete runs."""
    if compare_batch and compare_foreground: raise ValueError("Chỉ so sánh một thuật toán mỗi lần")
    for r in (base,candidate):
        if r.get('status')!='completed': raise ValueError('Benchmark chưa hoàn thành')
    for key in ('identity','config','environment','cache_policy','primary_weights'):
        a, b = base.get(key), candidate.get(key)
        if key == 'config' and compare_batch:
            import copy
            a, b = copy.deepcopy(a), copy.deepcopy(b)
            if not isinstance(a,dict) or not isinstance(b,dict) or a.get('method') not in ('asr','hybrid'):
                raise ValueError('So sánh batch cần ASR/Hybrid')
            if a.get('options',{}).get('recognition_mode') != 'adaptive' or b.get('options',{}).get('recognition_mode') != 'batch':
                raise ValueError('So sánh batch cần adaptive → batch')
            b['options']['recognition_mode'] = 'adaptive'
        if key == 'config' and compare_foreground:
            import copy
            a, b = copy.deepcopy(a), copy.deepcopy(b)
            if not isinstance(a,dict) or not isinstance(b,dict) or a.get('method') not in ('ocr','hybrid') or a.get('ocr_profile')!='smart_hybrid' or b.get('ocr_profile')!='foreground':
                raise ValueError('So sánh Foreground cần smart_hybrid → foreground trên OCR/Hybrid')
            b['ocr_profile']='smart_hybrid'
        if a != b or key not in base or key not in candidate: raise ValueError('Benchmark không tương đương: '+key)
    if base.get('ocr_weights')!=candidate.get('ocr_weights'): raise ValueError('Benchmark không tương đương: ocr_weights')
    for report in (base, candidate):
        validate_comparison_metrics(report)
    a,b=base['metrics'],candidate['metrics']; ta,tb=base['telemetry'],candidate['telemetry']
    checks={'cer_not_worse':b['cer']<=a['cer'], 'missed_time_not_worse':b['coverage']['missed_ms']<=a['coverage']['missed_ms'], 'extra_time_not_worse':b['coverage']['extra_ms']<=a['coverage']['extra_ms']}
    da,db=a.get('recognition_diagnostics'),b.get('recognition_diagnostics')
    if da is not None and db is not None:
        for field in ('uncovered_reference_cues','uncovered_prediction_cues','under_half_reference_cues','under_half_prediction_cues'):
            checks[field+'_not_worse']=_finite_metric(db[field],field)<=_finite_metric(da[field],field)
        if da.get('wer') is not None and db.get('wer') is not None:
            checks['wer_not_worse']=_finite_metric(db['wer'],'wer')<=_finite_metric(da['wer'],'wer')
        elif (da.get('wer') is None)!=(db.get('wer') is None):
            checks['wer_not_worse']=None
    elif (da is None)!=(db is None):
        checks['recognition_diagnostics_comparable']=None
    sa = da.get('strict_content') if da else None
    sb = db.get('strict_content') if db else None
    if sa is not None or sb is not None:
        def strict_valid(item):
            if not isinstance(item, dict) or item.get('policy') != 'nfc_case_punctuation_whitespace_v1':
                raise ValueError('Benchmark strict_content không hợp lệ')
            n, e = item.get('reference_chars'), item.get('edits')
            if type(n) is not int or type(e) is not int or n < 0 or e < 0:
                raise ValueError('Benchmark strict_content không hợp lệ')
            rate = item.get('cer')
            if n:
                if not math.isclose(_finite_metric(rate, 'strict_cer'), e/n, rel_tol=1e-12, abs_tol=0):
                    raise ValueError('Benchmark strict CER không nhất quán')
            elif rate is not None:
                raise ValueError('Benchmark strict CER không có tham chiếu')
        for item in (sa, sb):
            if item is not None: strict_valid(item)
        if sa is None or sb is None or sa['reference_chars'] != sb['reference_chars'] or not sa['reference_chars']:
            checks['strict_content_not_worse'] = None
        else:
            checks['strict_content_not_worse'] = sb['edits'] <= sa['edits']
    # The old global CER and interval coverage can both miss misplaced text.
    # Do not claim comparability with reports that lack the new metric.
    xa = da.get('temporal_content') if da else None
    xb = db.get('temporal_content') if db else None
    if xa is not None or xb is not None:
        for item in (xa, xb):
            if item is None: continue
            if not isinstance(item,dict) or item.get('policy')!='overlap_component_cer_v1':
                raise ValueError('Benchmark temporal_content không hợp lệ')
            n,e=item.get('reference_chars'),item.get('edits')
            if type(n) is not int or type(e) is not int or n<0 or e<0:
                raise ValueError('Benchmark temporal_content không hợp lệ')
            if n and not math.isclose(_finite_metric(item.get('cer'),'temporal_cer'),e/n,rel_tol=1e-12,abs_tol=0):
                raise ValueError('Benchmark temporal CER không nhất quán')
            if not n and item.get('cer') is not None:
                raise ValueError('Benchmark temporal CER không có tham chiếu')
        checks['temporal_content_not_worse'] = (None if xa is None or xb is None or not xa['reference_chars'] or xa['reference_chars']!=xb['reference_chars'] else xb['edits']<=xa['edits'])
    ids_a=a['boundaries'].get('matched_reference_ids'); ids_b=b['boundaries'].get('matched_reference_ids')
    comparable = None if ids_a is None or ids_b is None else set(ids_a)==set(ids_b)
    if ids_a is not None or ids_b is not None:
        checks['boundary_subset_comparable'] = True if comparable else None
    for side in ('onset','offset'):
        x,y=a['boundaries'][side],b['boundaries'][side]
        checks[side+'_p95_not_worse']=None if not x or not y or (ids_a is not None or ids_b is not None) and not comparable else y['p95_absolute_ms']<=x['p95_absolute_ms']
    checks['boundary_match_not_lower']=b['boundaries']['matched']>=a['boundaries']['matched']
    batch_status=(candidate.get('evidence',{}).get('recognition_performance',{}).get('batch_primary',{}).get('status')) if compare_batch else None
    if compare_batch: checks['batch_actually_ran'] = True if batch_status=='accepted' else None
    if compare_foreground:
        reused=(candidate.get('evidence',{}).get('dynamic_scan') or {}).get('foreground_reused',0)
        checks['foreground_actually_reused'] = True if type(reused) is int and reused>0 else None
    return dict(comparison_mode='smart_hybrid_to_foreground' if compare_foreground else 'adaptive_to_batch' if compare_batch else 'same_configuration',batch_status=batch_status,base=base['version'],candidate=candidate['version'],checks=checks,quality_gate='failed' if False in checks.values() else 'inconclusive' if None in checks.values() else 'passed',rtf_delta=tb['rtf']-ta['rtf'],ram_peak_delta_mib=(tb['sampled_peak_tree_rss_mib']-ta['sampled_peak_tree_rss_mib']) if ta.get('sampled_peak_tree_rss_mib') is not None and tb.get('sampled_peak_tree_rss_mib') is not None else None,speedup=ta['elapsed_seconds']/tb['elapsed_seconds'] if tb['elapsed_seconds']>0 else None,scope='Single clip; sampled memory, strict matched boundary subset; primary Whisper weights matched; verify same hardware, auxiliary models and FFmpeg/Tesseract manually. Not release-wide acceptance.')


def main(argv=None):
    parser=argparse.ArgumentParser(description='RC153 – Benchmark nhận dạng offline')
    sub=parser.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run'); run.add_argument('source');run.add_argument('reference');run.add_argument('output');run.add_argument('--method',choices=['asr','ocr','hybrid'],default='asr');run.add_argument('--model',default='small');run.add_argument('--language',default='zh');run.add_argument('--mode',default='adaptive',choices=['fast','balanced','adaptive','batch','precise','speech_first']);run.add_argument('--alignment',default='precise',choices=['fast','balanced','precise','ctc']);run.add_argument('--roi',type=float,nargs=4);run.add_argument('--ocr-language',default='chi_sim+eng');run.add_argument('--ocr-profile',default='adaptive',choices=['fast','balanced','adaptive','dynamic','smart_hybrid','foreground','precise']);run.add_argument('--recall',action='store_true');run.add_argument('--rescan-gaps',action='store_true',help='quét bù VAD + phục hồi chọn lọc độ phủ cao');run.add_argument('--ocr-engine',choices=['tesseract','rapid'],default='tesseract');run.add_argument('--workspace-policy',action='store_true');run.add_argument('--beam',type=int,choices=range(1,11),default=5)
    comp=sub.add_parser('compare');comp.add_argument('base',type=Path);comp.add_argument('candidate',type=Path);comp.add_argument('--compare-batch',action='store_true');comp.add_argument('--compare-foreground',action='store_true')
    args=parser.parse_args(argv)
    if args.command=='run':
        result=evaluate_run(args.source,args.reference,args.output,dict(model_size=args.model,language=args.language,recognition_mode=args.mode,beam_size=args.beam,alignment_mode=args.alignment,audio_enhancement='recall_auto' if args.recall else 'off',**({'rescan_gaps':True} if args.rescan_gaps else {})),method=args.method,roi=args.roi,ocr_language=args.ocr_language,ocr_profile=args.ocr_profile,ocr_engine=args.ocr_engine,workspace_policy=args.workspace_policy)
    else: result=compare_runs(*[json.loads(p.read_text(encoding='utf-8-sig')) for p in (args.base,args.candidate)],compare_batch=args.compare_batch,compare_foreground=args.compare_foreground)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 1 if result.get('quality_gate')=='failed' else 2 if result.get('quality_gate')=='inconclusive' else 0

if __name__=='__main__': raise SystemExit(main())
