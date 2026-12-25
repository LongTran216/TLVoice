"""RC153: serial fresh-process benchmark suites and conservative A/B acceptance."""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

from .recognition_acceptance import compare_runs, sha256
from .autonomous import atomic_json


def plan(manifest, base):
    """Validate the entire manifest before starting any inference."""
    repeats = manifest.get('repeats', 3)
    if type(repeats) is not int or not 1 <= repeats <= 10:
        raise ValueError('repeats phải từ 1 đến 10')
    clips = manifest['clips']
    if not isinstance(clips, list) or not clips:
        raise ValueError('Cần ít nhất một clip')
    seen = set(); jobs = []
    for clip in clips:
        name = clip['id']
        if not isinstance(name, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', name) or name.lower() in seen:
            raise ValueError('ID clip không hợp lệ hoặc trùng')
        seen.add(name.lower())
        source, reference = [(base / clip[k]).resolve() for k in ('source','reference')]
        if not source.is_file() or not reference.is_file():
            raise FileNotFoundError(f'{name}: thiếu nguồn hoặc SRT chuẩn')
        config = dict(manifest.get('defaults', {}), **clip.get('options', {}))
        allowed = {'method','model','language','mode','alignment','roi','ocr_language','ocr_profile','recall','ocr_engine','workspace_policy','beam','rescan_gaps'}
        if set(config)-allowed: raise ValueError(f'{name}: tùy chọn không hỗ trợ')
        choices = {'method': ('asr','ocr','hybrid'), 'model': ('tiny','base','small','medium','large-v3-turbo','large-v3'), 'mode': ('fast','balanced','adaptive','batch','precise','speech_first'), 'alignment': ('fast','balanced','precise','ctc'), 'ocr_profile': ('fast','balanced','adaptive','dynamic','smart_hybrid','foreground','precise'), 'ocr_engine': ('tesseract','rapid')}
        for key, values in choices.items():
            if key in config and config[key] not in values: raise ValueError(f'{name}: {key} không hợp lệ')
        roi = config.get('roi')
        if config.get('method','asr') != 'asr' and (not isinstance(roi,list) or len(roi)!=4 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in roi) or min(roi[2:])<=0 or roi[0]+roi[2]>1 or roi[1]+roi[3]>1):
            raise ValueError(f'{name}: cần ROI hợp lệ')
        for key in ('recall','workspace_policy','rescan_gaps'):
            if key in config and type(config[key]) is not bool: raise ValueError(f'{key} phải là boolean')
        if 'beam' in config and (type(config['beam']) is not int or not 1<=config['beam']<=10): raise ValueError('beam phải từ 1 đến 10')
        for key in ('language','ocr_language'):
            if key in config and (not isinstance(config[key],str) or not re.fullmatch(r'[A-Za-z0-9_+\-]+',config[key])): raise ValueError(f'{name}: ngôn ngữ không hợp lệ')
        flags = []
        for key,value in config.items():
            flag = '--'+key.replace('_','-')
            if key in ('recall','workspace_policy','rescan_gaps'):
                if value: flags.append(flag)
            elif key=='roi':
                if config.get('method','asr')!='asr': flags += [flag,*map(str,value)]
            else: flags += [flag,str(value)]
        for index in range(1,repeats+1):
            jobs.append(dict(id=name,repeat=index,source=str(source),reference=str(reference),flags=flags))
    return jobs


def run_suite(manifest_path, output, *, root=None, target=None):
    manifest_path, output = Path(manifest_path).resolve(), Path(output).resolve()
    jobs = plan(json.loads(manifest_path.read_text(encoding='utf-8-sig')), manifest_path.parent)
    root = Path(root or Path(__file__).resolve().parents[2])
    script = root/'scripts'/'benchmark_recognition.py'
    interpreter=sys.executable
    target_root=None
    if target is not None:
        target_root=Path(target).resolve()
        python=target_root/('.venv/Scripts/python.exe' if os.name=='nt' else '.venv/bin/python')
        if not python.is_file() or not (target_root/'src/vnvoice/__init__.py').is_file():
            raise ValueError('Target phải là thư mục VNVoice đã cài đặt')
        interpreter=str(python)
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema=1,status='running',manifest_sha256=sha256(manifest_path),target_root=str(target_root or root.resolve()),jobs=[])
    def save(): atomic_json(output/'suite.json',result)
    save()
    try:
        for i,job in enumerate(jobs,1):
            name = f"{job['id']}-{job['repeat']:02d}"
            entry = dict(id=job['id'],repeat=job['repeat'],report=f'{name}/report.json',status='running')
            result['jobs'].append(entry); save()
            print(f'[{i}/{len(jobs)}] {name}',flush=True)
            env=dict(os.environ, HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONUTF8='1')
            env['VNVOICE_BENCHMARK_ROOT']=str(target_root or root.resolve())
            env['VNVOICE_PORTABLE_ROOT']=str(target_root or root.resolve())
            cmd=[interpreter,str(script),'run',job['source'],job['reference'],str(output/name),*job['flags']]
            with (output/f'{name}.log').open('w',encoding='utf-8') as log:
                code=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,env=env,check=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
            entry.update(exit_code=code,status='failed')
            try:
                report=json.loads((output/entry['report']).read_text(encoding='utf-8'))
                if code==0 and report.get('status')=='completed': entry['status']='completed'
            except (OSError,ValueError): pass
            save()
        result['status']='completed' if all(j['status']=='completed' for j in result['jobs']) else 'failed'
    except BaseException:
        result['status']='interrupted'; save(); raise
    save(); return result


def compare_suites(base_path, candidate_path, *, compare_batch=False, compare_foreground=False, production=False):
    def load(path):
        path=Path(path); suite=json.loads(path.read_text(encoding='utf-8-sig'))
        if suite['status']!='completed': raise ValueError('Suite chưa hoàn thành')
        rows={}
        seen_reports=set()
        for job in suite['jobs']:
            key=(job['id'],job['repeat'])
            if key in rows or job['status']!='completed': raise ValueError('Job trùng hoặc chưa hoàn thành')
            p=(path.parent/job['report']).resolve()
            if not p.is_relative_to(path.parent.resolve()): raise ValueError('Đường dẫn report không hợp lệ')
            if p in seen_reports: raise ValueError('Report được dùng lặp lại trong suite')
            seen_reports.add(p)
            rows[key]=json.loads(p.read_text(encoding='utf-8-sig'))
        if not rows: raise ValueError('Suite rỗng')
        return rows
    a,b=load(base_path),load(candidate_path)
    if a.keys()!=b.keys(): raise ValueError('Hai suite không cùng clip/lần lặp')
    for rows in (a,b):
        versions={r['version'] for r in rows.values()}
        if len(versions)!=1: raise ValueError('Suite có nhiều phiên bản')
        first={}
        for (name,_),r in rows.items():
            if name in first:
                for field in ('identity','config','environment','cache_policy','primary_weights','ocr_weights'):
                    if first[name].get(field)!=r.get(field): raise ValueError(f'{name}: điều kiện thay đổi giữa các lần lặp: {field}')
            else: first[name]=r
    results=[]
    for key in sorted(a):
        comparison=compare_runs(a[key],b[key],compare_batch=compare_batch,compare_foreground=compare_foreground)
        results.append(dict(id=key[0],repeat=key[1],**comparison))
    clips=[]
    for name in sorted({key[0] for key in a}):
        keys=[k for k in a if k[0]==name]
        ta=median(a[k]['telemetry']['elapsed_seconds'] for k in keys)
        tb=median(b[k]['telemetry']['elapsed_seconds'] for k in keys)
        clips.append(dict(id=name,repeats=len(keys),base_median_seconds=ta,candidate_median_seconds=tb,speedup=ta/tb if tb>0 else None,base_median_rtf=median(a[k]['telemetry']['rtf'] for k in keys),candidate_median_rtf=median(b[k]['telemetry']['rtf'] for k in keys)))
    gates=[r['quality_gate'] for r in results]
    gate='failed' if 'failed' in gates else 'inconclusive' if 'inconclusive' in gates else 'passed'
    experiment_gate = None
    if compare_batch or compare_foreground:
        # A relative quality pass is not proof of absolute accuracy. Require
        # repeatability, a material speed gain on every clip, and RAM evidence.
        speed_ok = all(c['speedup'] is not None and c['speedup'] >= 1.10 for c in clips)
        distinct_sources = {a[k]['identity'].get('source_sha256') for k in a}
        distinct_sources.discard(None)
        repeat_ok = len(distinct_sources) >= 3 and all(c['repeats'] >= 3 for c in clips)
        ram = [r['ram_peak_delta_mib'] for r in results]
        ram_ok = all(x is not None and math.isfinite(x) and x <= 256 for x in ram)
        checks = dict(quality=gate, speed_ok=speed_ok, repeat_ok=repeat_ok, ram_ok=ram_ok)
        status = 'failed' if gate=='failed' or not speed_ok or any(x is not None and x>256 for x in ram) else 'inconclusive' if gate!='passed' or not repeat_ok or not ram_ok else 'passed_for_review'
        experiment_gate = dict(status=status, checks=checks, min_speedup=1.10, min_clips=3, min_repeats=3, max_extra_sampled_rss_mib=256, auto_enable=False)
    from .recognition_benchmark_metrics import suite_summary
    summaries=dict(base=suite_summary(a),candidate=suite_summary(b))
    from .benchmark_readiness import telemetry_summary
    profiling=dict(base=telemetry_summary(a),candidate=telemetry_summary(b))
    if production:
        from .benchmark_gate import production_gate
        strict_gate=production_gate(a,b,results,clips)
    else: strict_gate=None
    return dict(production_gate=strict_gate,recognition_summary=summaries,profiling=profiling,experiment_gate=experiment_gate,quality_gate=gate,clips=clips,comparisons=results,scope='Strict per-run quality checks; median speed per clip. No automatic release approval. Auxiliary model identity and background conditions require review.')


def main(argv=None):
    p=argparse.ArgumentParser(description='RC153 – nghiệm thu nhận dạng nhiều clip')
    sub=p.add_subparsers(dest='command',required=True)
    pre=sub.add_parser('preflight');pre.add_argument('manifest')
    run=sub.add_parser('run');run.add_argument('manifest');run.add_argument('output');run.add_argument('--target')
    comp=sub.add_parser('compare');comp.add_argument('base');comp.add_argument('candidate');comp.add_argument('--compare-batch',action='store_true');comp.add_argument('--compare-foreground',action='store_true')
    comp.add_argument('--production',action='store_true',help='Strict recognition evidence and performance review gate')
    args=p.parse_args(argv)
    if args.command=='preflight':
        from .benchmark_readiness import inspect_jobs
        manifest=Path(args.manifest).resolve()
        try:
            result=inspect_jobs(plan(json.loads(manifest.read_text(encoding='utf-8-sig')),manifest.parent))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            result=dict(status='blocked',issues=[str(exc)],production_corpus=False)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0 if result['status']=='ready_for_review' else 1
    result=run_suite(args.manifest,args.output,target=args.target) if args.command=='run' else compare_suites(args.base,args.candidate,compare_batch=args.compare_batch,compare_foreground=args.compare_foreground,production=args.production)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    experiment = (result.get('experiment_gate') or {}).get('status')
    strict = (result.get('production_gate') or {}).get('status')
    if strict=='failed': return 1
    if strict=='inconclusive': return 2
    return 1 if result.get('status')=='failed' or result.get('quality_gate')=='failed' or experiment=='failed' else 2 if result.get('quality_gate')=='inconclusive' or experiment=='inconclusive' else 0

if __name__=='__main__': raise SystemExit(main())
