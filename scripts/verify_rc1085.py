"""RC1085 source-candidate gate. Full Windows/pytest/model certification is separate."""
from pathlib import Path
import argparse, ast, json, os, platform, re, subprocess, sys, time, tomllib
from production_acceptance import source_fingerprint
from audit_rc1075_architecture import inventory
from benchmark_rc1082_unified import compare
ROOT=Path(__file__).resolve().parents[1]
GROUPS={
    'decision':['test_rc1085_decision'],
    'region_attempts':['test_rc1084_region_attempts'],
    'timing_scope':['test_rc1083_timing_scope'],
    'real_media_fixture':['test_rc1082_media_acceptance'],
    'other_unittest_regression':['test_speaker_casting','test_speaker_supervisor','test_balanced_removal_12331','test_162_appearance'],
    'mixed_handoff':['test_rc1082_mixed_handoff'],
    'legacy_recovery':['test_rc1082_legacy_recovery_bridge'],
    'session_integrity':['test_rc1082_session_integrity'],
    'unified_convergence':['test_rc1082_unified_convergence'],
    'convergence':['test_rc1081_convergence'],
    'acoustic_recovery':['test_rc1080_acoustic_recovery'],
    'quality_controller':['test_rc1079_quality_controller'],
    'gap_cache_regression':['test_rc1008_gap'],
    'recognition_orchestrator':['test_rc1078_recognition_orchestrator'],
    'recovery_controller':['test_rc1077_recovery_controller'],
    'architecture_refactor':['test_rc1076_architecture'],
    'outcome':['test_rc1075_outcome'],
    'recent':['test_rc1067_dual_upgrade','test_rc1068_dual_evidence','test_rc1069_exchange_preflight','test_rc1070_target_context','test_rc1071_postposed_boundary'],
    'core':['test_rc1003_review','test_rc1004_session','test_rc1005_context','test_rc1006_integrity','test_rc1007_runtime','test_rc1008_gap'],
}
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline',type=Path,help='Extracted untouched RC1081/VNVoice root')
    parser.add_argument('--session-baseline',type=Path,help='Extracted original RC1082/VNVoice root')
    parser.add_argument('--mixed-baseline',type=Path,help='Extracted RC1082 Completion Integrity/VNVoice root')
    parser.add_argument('--next-baseline',type=Path,required=True,help='Extracted RC1082 Source Closure/VNVoice root')
    parser.add_argument('--region-baseline',type=Path,required=True,help='Extracted RC1083 Timing Evidence/VNVoice root')
    parser.add_argument('--decision-baseline',type=Path,required=True,help='Extracted untouched RC1084/VNVoice root')
    a=parser.parse_args();folder=a.output.resolve();folder.mkdir(parents=True,exist_ok=False)
    start=source_fingerprint(ROOT)
    report=dict(schema=1,source_sha256=start,platform=platform.platform(),python=sys.version,
                scope='Source candidate checks, mocked providers and static syntax. Full Windows/DPI/model/portable acceptance NOT performed.',
                groups={},release_certified=False)
    errors=[];count=0
    for base in ['src','scripts','tests']:
        for f in (ROOT/base).rglob('*.py'):
            count+=1
            try:ast.parse(f.read_text(encoding='utf-8-sig'),filename=str(f))
            except (SyntaxError,UnicodeError) as e:errors.append([str(f.relative_to(ROOT)),str(e)])
    report['syntax']=dict(files=count,errors=errors,passed=not errors)
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT/'src'),str(ROOT/'tests')]),
             PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    for name,modules in GROUPS.items():
        t=time.monotonic()
        try:
            p=subprocess.run([sys.executable,'-m','unittest','-v',*modules],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
            log=p.stdout+'\n'+p.stderr
            matches=re.findall(r'^Ran (\d+) tests? in ',log,re.M)
            # No silent skip, expected failures, empty collection or failed process.
            passed=p.returncode==0 and len(matches)==1 and int(matches[0])>0 and bool(re.search(r'^OK\s*$',log,re.M)) and not re.search(r'^OK \(',log,re.M)
            result=dict(exit_code=p.returncode,tests=int(matches[0]) if len(matches)==1 else 0,passed=passed)
        except subprocess.TimeoutExpired as e:
            log=str(e);result=dict(passed=False,tests=0,error='timeout')
        (folder/(name+'.log')).write_text(log,encoding='utf-8')
        result['seconds']=round(time.monotonic()-t,3);report['groups'][name]=result
        print(name,result,flush=True)
    architecture=inventory(ROOT);write(folder/'architecture.json',architecture)
    report['architecture']=dict(modules=architecture['modules'],edges=architecture['edge_count'],cycles=len(architecture['cyclic_groups']),passed=True)
    if a.baseline:
        try:
            benchmark=compare(a.baseline.resolve(),ROOT,'18.0.267rc1085');write(folder/'benchmark.json',benchmark)
            report['benchmark']=dict(passed=benchmark['passed'],gates=benchmark['gates'],baseline=benchmark['baseline_version'])
            if benchmark['baseline_version']!='18.0.263rc1081':report['benchmark']['passed']=False
        except (OSError,ValueError,subprocess.SubprocessError) as e:report['benchmark']=dict(passed=False,error=str(e))
    else:report['benchmark']=dict(passed=None,status='not_run; baseline not provided')
    if a.session_baseline:
        from benchmark_rc1082_session import compare as compare_session
        try:
            result=compare_session(a.session_baseline.resolve(),ROOT)
            write(folder/'session_benchmark.json',result)
            report['session_benchmark']=dict(passed=result['passed'],gates=result['gates'])
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            report['session_benchmark']=dict(passed=False,error=str(e))
    else:report['session_benchmark']=dict(passed=None,status='not_run; original RC1082 baseline not provided')
    if a.mixed_baseline:
        from benchmark_rc1082_mixed_handoff import compare as compare_mixed
        try:
            result=compare_mixed(a.mixed_baseline.resolve(),ROOT)
            write(folder/'mixed_benchmark.json',result)
            report['mixed_benchmark']=dict(passed=result['passed'],gates=result['gates'])
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            report['mixed_benchmark']=dict(passed=False,error=str(e))
    else:report['mixed_benchmark']=dict(passed=None,status='not_run; prior completion baseline not provided')
    report['version']=tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    from ast import literal_eval
    decl=ast.parse((ROOT/'src/vnvoice/__init__.py').read_text(encoding='utf-8')).body[0]
    report['version_consistent']=literal_eval(decl.value)==report['version']=='18.0.267rc1085'
    from benchmark_rc1083_timing import compare as compare_next
    try:
        result=compare_next(a.next_baseline.resolve(),ROOT,'18.0.267rc1085')
        write(folder/'timing_benchmark.json',result)
        report['timing_benchmark']=dict(passed=result['passed'],gates=result['gates'])
    except (OSError,ValueError,subprocess.SubprocessError) as e:report['timing_benchmark']=dict(passed=False,error=str(e))
    from benchmark_rc1084_regions import compare as compare_regions
    try:
        result=compare_regions(a.region_baseline.resolve(),ROOT,'18.0.267rc1085')
        write(folder/'region_benchmark.json',result)
        report['region_benchmark']=dict(passed=result['passed'],gates=result['gates'])
    except (OSError,ValueError,subprocess.SubprocessError) as e:report['region_benchmark']=dict(passed=False,error=str(e))
    from benchmark_rc1085_decision import compare as compare_decision
    try:
        result=compare_decision(a.decision_baseline.resolve(),ROOT)
        write(folder/'decision_benchmark.json',result)
        report['decision_benchmark']=dict(passed=result['passed'],gates=result['gates'])
    except (OSError,ValueError,subprocess.SubprocessError) as e:report['decision_benchmark']=dict(passed=False,error=str(e))
    report['source_unchanged']=source_fingerprint(ROOT)==start
    report['focused_tests_passed']=sum(g['tests'] for g in report['groups'].values() if g['passed'])
    passed=(report['syntax']['passed'] and report['version_consistent'] and report['source_unchanged']
            and all(g['passed'] for g in report['groups'].values()) and report['benchmark']['passed'] is True
            and report['session_benchmark']['passed'] is True
            and report['mixed_benchmark']['passed'] is True and report['timing_benchmark']['passed'] is True and report['region_benchmark']['passed'] is True and report['decision_benchmark']['passed'] is True)
    report['source_gate_passed']=passed
    report['full_regression']='not_run'
    report['windows_dpi']='not_run'
    report['real_model_quality']='not_run'
    report['portable_offline']='not_run'
    write(folder/'acceptance.json',report)
    print('Source candidate gate:', 'PASS' if passed else 'FAIL', '(not production certified)')
    return 0 if passed else 1

if __name__=='__main__':sys.exit(main())
