"""Run real local model smoke via the *packaged EXE*. Not release certification.
Disconnect networking manually for an offline trial; flags alone are not isolation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
sys.path.insert(0, str(ROOT/'portable_build'))
from vnvoice import __version__
from vnvoice.autonomous import atomic_json
from vnvoice.managed_process import managed_popen
from vnvoice.model_manager import WHISPER_MODELS
from vnvoice.model_smoke_evidence import positive, valid_metrics
from verify_portable import verify

ENGINES = ('tts','asr','sherpa')


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def valid_result(data, engine, model):
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data.get('schema') != 1 or data.get('version') != __version__ or data.get('frozen') is not True or data.get('status') != 'passed' or data.get('engine') != engine or data.get('model') != model or not positive(data.get('seconds')):
        return False
    return valid_metrics(data.get('metrics'), engine)


def run_engine(exe, folder, speech, model, engine, timeout):
    folder.mkdir()
    request = folder/'request.json'
    atomic_json(request, {'engine':engine,'model':model,'speech':str(speech)})
    row = {'engine':engine,'status':'failed'}
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               HF_DATASETS_OFFLINE='1', VNVOICE_INSTALL_OFFLINE='1')
    try:
        with managed_popen([str(exe),'--vnvoice-worker','model_smoke',str(request)], cwd=exe.parent, env=env) as proc:
            row['exit_code'] = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        row['status'] = 'timeout'
        return row
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        row['error'] = str(exc)
        return row
    try:
        data = json.loads((folder/'result.json').read_text(encoding='utf-8'))
        row['evidence'] = data
        if row['exit_code'] == 0 and valid_result(data,engine,model):
            row['status'] = 'passed'
    except (OSError, ValueError):
        row['error'] = 'Missing or invalid worker report'
    return row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--portable',type=Path,required=True)
    parser.add_argument('--speech',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--model',choices=WHISPER_MODELS,default='small')
    parser.add_argument('--timeout',type=int,default=900)
    args=parser.parse_args(argv)
    if sys.platform != 'win32':
        parser.error('Packaged Windows runtime must be tested on Windows')
    root, speech, output = (p.resolve() for p in (args.portable,args.speech,args.output))
    if args.timeout < 1 or not speech.is_file() or speech.suffix.lower() != '.wav' or not root.is_dir():
        parser.error('Existing bundle, WAV and positive timeout required')
    if output.is_relative_to(root):
        parser.error('Report directory must be outside the Portable bundle')
    output.mkdir(parents=True,exist_ok=False)
    exe = root/('VNVoice_Studio_18_RC'+__version__.split('rc')[-1]+'.exe')
    report = {'schema':1,'version':__version__,'status':'incomplete','release_certified':False,
              'network_isolation_verified':False,'model':args.model,'engines':[],
              'scope':'Packaged model smoke only; GUI, physical DPI, quality and disconnected network require separate verification.'}
    def save(): atomic_json(output/'portable_runtime.json', report)
    save()
    report['inventory_failures'] = verify(root)
    if report['inventory_failures']:
        save(); return 2
    report['exe_sha256'] = sha256(exe)
    report['speech_sha256'] = sha256(speech)
    save()
    try:
        for engine in ENGINES:
            print('Portable:',engine,flush=True)
            report['engines'].append(run_engine(exe,output/engine,speech,args.model,engine,args.timeout))
            save()
    except KeyboardInterrupt:
        report['interrupted'] = True
        save(); return 2
    report['inputs_unchanged'] = (sha256(exe)==report['exe_sha256'] and sha256(speech)==report['speech_sha256'])
    if report['inputs_unchanged'] and all(row['status']=='passed' for row in report['engines']):
        report['status']='smoke_passed'
    save()
    print(output/'portable_runtime.json',flush=True)
    return 0 if report['status']=='smoke_passed' else 2


if __name__=='__main__':
    raise SystemExit(main())
