"""Run rigorous paired local-model corpus acceptance, preserving exact source provenance.
No model downloads, no release certification. Run on installed Windows 11 CPU runtime."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

from production_acceptance import ROOT, source_fingerprint, run_probe

def target_supported():
    return (sys.platform == 'win32' and sys.version_info[:2] == (3,11)
            and platform.machine().lower() in ('amd64','x86_64')
            and sys.getwindowsversion().build >= 22000)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,required=True,help='Installed, unchanged RC1085 or RC1086 Recheck source')
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--timeout',type=int,default=28800,help='Maximum seconds per entire suite (default 8h)')
    a=p.parse_args(argv)
    baseline,manifest,output=(x.resolve() for x in (a.baseline,a.manifest,a.output))
    if a.timeout<1 or not manifest.is_file() or baseline==ROOT or not (baseline/'src/vnvoice/__init__.py').is_file():
        p.error('Distinct existing baseline source, manifest and positive timeout required')
    if output.is_relative_to(ROOT/'src') or output.is_relative_to(baseline/'src'):
        p.error('Output must not modify either code tree')
    if not target_supported():
        p.error('Real model quality acceptance requires Windows 11 AMD64 and Python 3.11.')
    if not (ROOT/'uv.lock').is_file() or not (baseline/'.venv/Scripts/python.exe').is_file():
        p.error('Install the exact candidate dependency lock and baseline runtime first.')
    sys.path.insert(0,str(ROOT/'src'))
    from vnvoice.atomic_storage import write_json
    from vnvoice.recognition_acceptance import sha256
    from vnvoice.acceptance_suite import plan, compare_suites
    from vnvoice.benchmark_readiness import inspect_jobs
    output.mkdir(parents=True,exist_ok=False)
    report=dict(schema=1,status='incomplete',release_certified=False,source_sha256=source_fingerprint(ROOT),
                baseline_sha256=source_fingerprint(baseline),manifest_sha256=sha256(manifest),
                python=sys.version,platform=platform.platform(),checks={})
    def save(): write_json(output/'quality_acceptance.json',report,indent=2,durable=True)
    save()
    try:
        from vnvoice.rc1086_long_corpus import verify_long_corpus,has_video_and_audio
        manifest_data=json.loads(manifest.read_text(encoding='utf-8-sig'))
        jobs=plan(manifest_data,manifest.parent)
        preflight=inspect_jobs(jobs)
        report['preflight']=preflight
        long_gate=verify_long_corpus(manifest_data,preflight,video_probe=lambda path:has_video_and_audio(manifest.parent/path))
        report['bilingual_long_corpus']=long_gate
        save()
        if preflight.get('status')!='ready_for_review' or preflight.get('production_corpus') is not True:
            report['error']='Corpus requires distinct media, valid references and at least three repeats per clip.'
            save()
            return 2
        if long_gate['status']!='ready_for_review':
            report['error']='Missing qualifying long Chinese/Vietnamese videos with human-checked source subtitles.'
            save()
            return 2
        env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONUTF8='1',HF_HUB_OFFLINE='1',
                 TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',VNVOICE_INSTALL_OFFLINE='1',
                 PYTHONDONTWRITEBYTECODE='1')
        env.pop('PYTHONOPTIMIZE',None)
        with tempfile.TemporaryDirectory(prefix='vnvoice-quality-') as tmp:
            for label,target in [('baseline',baseline),('candidate',ROOT)]:
                print(label,flush=True)
                env['VNVOICE_DATA_DIR']=str(Path(tmp)/label)
                row=run_probe(label,[sys.executable,'-m','vnvoice.acceptance_suite','run',str(manifest),
                    str(output/label),'--target',str(target)],env,a.timeout,output)
                report['checks'][label]=row
                save()
                if row['status']!='passed':
                    return 2
        result=compare_suites(output/'baseline/suite.json',output/'candidate/suite.json',production=True)
        write_json(output/'comparison.json',result,indent=2)
        report['production_gate']=result['production_gate']
        # Benchmark runs cannot be transferred to a changed source even if the RC number matches.
        report['inputs_unchanged']=(source_fingerprint(ROOT)==report['source_sha256']
            and source_fingerprint(baseline)==report['baseline_sha256'] and sha256(manifest)==report['manifest_sha256']
            and inspect_jobs(jobs)==preflight)
        if report['inputs_unchanged'] and result['production_gate']['status']=='passed_for_review':
            report['status']='passed_for_review'
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,KeyboardInterrupt) as exc:
        report['error']=f'{type(exc).__name__}: {exc}'
    save()
    return 0 if report['status']=='passed_for_review' else 2

if __name__=='__main__':
    raise SystemExit(main())
