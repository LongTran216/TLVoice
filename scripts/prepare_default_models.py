"""Default CPU model preparation; offline mode never calls download functions."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def roots(root=ROOT):
    candidates = [root]
    candidates.extend(Path(p) for p in os.environ.get('VNVOICE_MODEL_SEARCH_ROOTS','').split(os.pathsep) if p)
    for parent in (root.parent, root.parent.parent):
        try:
            candidates.extend(p for p in sorted(parent.glob('VNVoice*'))[:100] if p.is_dir())
        except OSError:
            pass
    return list(dict.fromkeys(p.resolve() for q in candidates for p in (q,q/'VNVoice')))

def reuse_file(target, candidates, valid):
    target = Path(target)
    if valid(target): return True
    for source in candidates:
        source = Path(source)
        if source.resolve() == target.resolve() or not valid(source): continue
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=target.parent, suffix='.part'); os.close(fd)
        try:
            shutil.copyfile(source, temp)
            if not valid(Path(temp)): continue
            os.replace(temp,target)
            return True
        finally: Path(temp).unlink(missing_ok=True)
    return False

def smoke(code, timeout=180, offline=True):
    env = dict(os.environ)
    if offline: env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    subprocess.run([sys.executable,'-c',code], cwd=ROOT, env=env, timeout=timeout, check=True)

def sherpa_probe(path):
    import sherpa_onnx as s
    import numpy as np
    cfg=s.OfflineSpeakerDiarizationConfig(segmentation=s.OfflineSpeakerSegmentationModelConfig(pyannote=s.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(path/'segmentation.onnx')),num_threads=1,provider='cpu'),embedding=s.SpeakerEmbeddingExtractorConfig(model=str(path/'embedding.onnx'),num_threads=1,provider='cpu'),clustering=s.FastClusteringConfig(num_clusters=-1,threshold=.5))
    if not cfg.validate(): raise RuntimeError('Invalid Sherpa configuration')
    engine=s.OfflineSpeakerDiarization(cfg)
    engine.process(np.zeros(engine.sample_rate*12,dtype=np.float32))

def prepare_sherpa(offline):
    from vnvoice import sherpa_models as s
    target=s.model_root()
    candidates=[r/'models'/'sherpa_onnx' for r in roots()]
    for path in [target,*candidates]:
        if s.missing(path): continue
        try: smoke('import sys; sys.path.insert(0,'+repr(str(ROOT/'scripts'))+'); from prepare_default_models import sherpa_probe; from pathlib import Path; sherpa_probe(Path('+repr(str(path))+'))')
        except (OSError,subprocess.SubprocessError): continue
        if path != target:
            if os.environ.get('VNVOICE_SHERPA_MODEL_DIR'): continue
            s.set_root(path)
        return 'READY'
    if offline: return 'PARTIAL'
    s.install()
    smoke('import sys; sys.path.insert(0,'+repr(str(ROOT/'scripts'))+'); from prepare_default_models import sherpa_probe; from vnvoice.sherpa_models import model_root; sherpa_probe(model_root())')
    return 'READY'

def prepare_classifier(offline):
    from vnvoice import voice_classifier as v
    target=v.model_path()
    candidates=[r/'models'/'voice_classifier'/v.model_spec()[2] for r in roots()]
    if not reuse_file(target,candidates,v.valid_model):
        if offline: return 'PARTIAL'
        v.install_model()
    smoke('import numpy as np; from vnvoice.voice_classifier import Classifier, SpeechGate; Classifier()(np.zeros(16000,dtype=np.float32)); SpeechGate()(np.zeros(32000,dtype=np.float32))')
    return 'READY'

def prepare_whisper(offline, name='small'):
    from vnvoice.model_manager import inspect_model, model_path, download_whisper
    target=model_path(name)
    candidates=[r/'models'/'whisper'/name for r in roots()]
    from huggingface_hub.constants import HF_HUB_CACHE
    repo={'small':'models--Systran--faster-whisper-small','large-v3-turbo':'models--mobiuslabsgmbh--faster-whisper-large-v3-turbo'}[name]
    candidates.extend((Path(HF_HUB_CACHE)/repo/'snapshots').glob('*'))
    def probe(path):
        smoke('from faster_whisper import WhisperModel; import numpy as np; m=WhisperModel('+repr(str(path))+',device="cpu",compute_type="int8",cpu_threads=2,local_files_only=True); segments,_=m.transcribe(np.zeros(16000,dtype=np.float32),language="vi",beam_size=1); list(segments)')
    for path in [target,*candidates]:
        if not all((path/f).is_file() and (path/f).stat().st_size for f in ('model.bin','config.json','tokenizer.json')): continue
        try: probe(path)
        except (OSError,subprocess.SubprocessError): continue
        if path.resolve()!=target.resolve():
            target.mkdir(parents=True,exist_ok=True)
            for f in path.iterdir():
                if f.is_file():
                    import hashlib
                    def digest(p):
                        with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
                    expected=digest(f)
                    reuse_file(target/f,[f],lambda p: p.is_file() and p.stat().st_size==f.stat().st_size and digest(p)==expected)
            probe(target)
        return 'READY'
    if offline: return 'PARTIAL'
    if inspect_model(name)['ready']: raise RuntimeError('Existing Whisper files failed inference; move damaged model aside before retrying')
    download_whisper(name,allow_network=True); probe(target)
    return 'READY'

def prepare_vieneu(offline):
    # SDK controls repository selection; do not claim readiness from import alone.
    code='import tempfile; from pathlib import Path; import soundfile as sf; from vnvoice.engine import VieNeuEngine; d=tempfile.TemporaryDirectory(); p=str(Path(d.name)/"sample.wav"); VieNeuEngine().synthesize("Xin chào.",p); a,s=sf.read(p); assert len(a)>0 and s>0'
    if offline: return 'UNVERIFIED'  # SDK offline contract is not established.
    smoke(code,timeout=900,offline=False)
    return 'READY'

def prepare_all(offline, include_vieneu=True, include_turbo=False):
    result={}
    engines=[('Sherpa',prepare_sherpa),('Voice Classifier + VAD',prepare_classifier),('Whisper small',prepare_whisper),('VieNeu',prepare_vieneu)]
    if include_turbo: engines.append(('Whisper large-v3-turbo',lambda offline:prepare_whisper(offline,'large-v3-turbo')))
    for name,fn in engines:
        print(f'Preparing {name} ...', flush=True)
        try: status=fn(offline) if name!='VieNeu' or include_vieneu else 'UNVERIFIED'
        except Exception as exc:
            print(f'{name}: {type(exc).__name__}: {exc}',flush=True); status='FAILED'
        result[name]=status; print(f'{name}: {status}',flush=True)
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--offline',action='store_true'); p.add_argument('--skip-vieneu',action='store_true'); p.add_argument('--turbo',action='store_true'); args=p.parse_args()
    result=prepare_all(args.offline,not args.skip_vieneu,args.turbo)
    path=ROOT/'reports'/'model_readiness.json'; path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    return 0 if all(v=='READY' for v in result.values()) else 2

if __name__=='__main__': raise SystemExit(main())
