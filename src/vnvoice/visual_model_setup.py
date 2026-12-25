"""Explicit optional AV installation; never downloads or executes upstream code at GUI startup."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

URL = 'https://huggingface.co/opencv/opencv_zoo/resolve/d4938dfc9d4ec5d098bfa33e98b3f3345a236586/models/face_detection_yunet/face_detection_yunet_2023mar.onnx'
SHA = '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4'
REPO = 'https://github.com/Junhua-Liao/Light-ASD.git'


def paths(root):
    root = Path(root).resolve()
    repo = root / 'tools' / 'Light-ASD'
    return root / 'models' / 'visual_speaker' / 'face_detection_yunet_2023mar.onnx', repo, repo / 'weight' / 'finetuning_TalkSet.model'


def valid_yunet(path):
    try:
        return path.stat().st_size < 1024*1024 and hashlib.sha256(path.read_bytes()).hexdigest() == SHA
    except OSError:
        return False


def valid_repo(repo, weights):
    if not ((repo/'model'/'Model.py').is_file() and weights.is_file() and 1024 < weights.stat().st_size <= 128*1024*1024): return False
    with weights.open('rb') as f:
        return not f.read(64).startswith(b'version https://git-lfs')


def installed_paths(root):
    model, repo, weights = paths(root)
    try:
        if valid_yunet(model) and valid_repo(repo, weights):
            return [str(p) for p in (model, repo, weights)]
    except OSError:
        pass
    return []


def fetch_yunet(model, opener=urllib.request.urlopen):
    if valid_yunet(model): return
    if model.exists(): raise ValueError('Existing YuNet has unexpected hash; move it aside manually.')
    model.parent.mkdir(parents=True, exist_ok=True)
    with opener(URL, timeout=60) as response:
        data = response.read(1024*1024+1)
    if len(data)>1024*1024 or hashlib.sha256(data).hexdigest()!=SHA:
        raise ValueError('YuNet checksum mismatch')
    with tempfile.NamedTemporaryFile(dir=model.parent, delete=False) as f:
        tmp=Path(f.name)
        f.write(data)
    try:
        tmp.replace(model)
    finally:
        tmp.unlink(missing_ok=True)


SFACE_URL = 'https://huggingface.co/opencv/opencv_zoo/resolve/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx'
SFACE_SHA = '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'
SFACE_LIMIT = 48*1024*1024


def sface_path(root):
    return paths(root)[0].with_name('face_recognition_sface_2021dec.onnx')


def valid_sface(path):
    try:
        if not 0 < path.stat().st_size <= SFACE_LIMIT: return False
        with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()==SFACE_SHA
    except OSError: return False


def fetch_sface(path, opener=urllib.request.urlopen):
    if valid_sface(path): return
    if path.exists(): raise ValueError('Existing SFace checksum mismatch; move aside manually.')
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            tmp=Path(f.name); total=0; digest=hashlib.sha256()
            with opener(SFACE_URL,timeout=60) as response:
                while chunk:=response.read(1024*1024):
                    total+=len(chunk)
                    if total>SFACE_LIMIT: raise ValueError('SFace download too large')
                    digest.update(chunk); f.write(chunk)
        if digest.hexdigest()!=SFACE_SHA: raise ValueError('SFace checksum mismatch')
        if path.exists(): raise ValueError('SFace destination appeared during download')
        tmp.replace(path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)


def verify_sface(root):
    import cv2
    import numpy as np
    path=sface_path(root)
    if not valid_sface(path): raise ValueError('Missing or invalid SFace; install with --sface')
    net=cv2.FaceRecognizerSF.create(str(path),'',cv2.dnn.DNN_BACKEND_OPENCV,cv2.dnn.DNN_TARGET_CPU)
    value=np.asarray(net.feature(np.zeros((112,112,3),np.uint8)))
    if value.size!=128 or not np.isfinite(value).all(): raise ValueError('Invalid SFace output')
    return {'path':str(path),'sha256':SFACE_SHA,'synthetic_smoke':True}


def install_repo(repo, weights, run=subprocess.run):
    if repo.exists():
        if not valid_repo(repo, weights): raise ValueError('Existing Light-ASD incomplete; inspect or move it aside.')
        return
    repo.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=repo.parent) as stage:
        target=Path(stage)/'Light-ASD'
        run(['git','clone','--depth','1',REPO,str(target)],check=True,timeout=600)
        if not valid_repo(target,target/'weight'/weights.name):
            raise ValueError('Official checkpoint missing or LFS pointer; inspect repository and git-lfs.')
        target.rename(repo)


def check_opencv(cv2, *, sface=False):
    """Capability gate, not a major-version whitelist; actual inference follows."""
    required = ['FaceDetectorYN.create', 'dnn.DNN_BACKEND_OPENCV', 'dnn.DNN_TARGET_CPU']
    if sface: required.append('FaceRecognizerSF.create')
    missing = []
    for name in required:
        value = cv2
        for part in name.split('.'):
            value = getattr(value, part, None)
        if value is None or (name.endswith('.create') and not callable(value)):
            missing.append(name)
    if missing:
        raise RuntimeError(f"OpenCV {getattr(cv2, '__version__', '?')} incompatible: missing {', '.join(missing)}; Python: {sys.executable}. Run VERIFY_VISUAL_SPEAKER.bat --diagnose.")


def environment_info():
    from importlib.metadata import version, PackageNotFoundError
    packages = {}
    for name in ('opencv-python','opencv-python-headless','opencv-contrib-python','opencv-contrib-python-headless','numpy','torch','torchaudio','python-speech-features'):
        try: packages[name] = version(name)
        except PackageNotFoundError: pass
    variants = [name for name in packages if name.startswith('opencv-')]
    result = {'python':sys.executable,'packages':packages,'opencv_variants':variants}
    if len(variants)>1:
        result['warning']='Multiple OpenCV distributions share cv2; resolve explicitly before reinstalling.'
    try:
        import cv2
        result.update(opencv=cv2.__version__,opencv_file=str(cv2.__file__))
        for key, face in [('yunet_api',False),('sface_api',True)]:
            try: check_opencv(cv2,sface=face); result[key]=True
            except RuntimeError as exc: result[key]=False; result[key+'_error']=str(exc)
    except Exception as exc: result['opencv_import_error']=str(exc)
    return result


def dependencies(*, sface=False):
    import torch
    if torch.version.cuda is not None: raise RuntimeError('Use VNVoice CPU PyTorch environment (INSTALL.bat).')
    try: import cv2
    except Exception as exc: raise RuntimeError(f'Cannot import cv2 in {sys.executable}: {exc}. Run VERIFY_VISUAL_SPEAKER.bat --diagnose.') from exc
    check_opencv(cv2,sface=sface)
    from python_speech_features import mfcc
    return torch, cv2, mfcc


def install_dependencies(*, sface=False):
    import importlib.util
    import torch
    if torch.version.cuda is not None: raise RuntimeError('CPU PyTorch required; run INSTALL.bat first.')
    packages=[]
    if importlib.util.find_spec('cv2') is None: packages.append('opencv-python>=4.8,<5')
    else:
        import cv2
        check_opencv(cv2,sface=sface)
    if importlib.util.find_spec('python_speech_features') is None: packages.append('python_speech_features==0.6')
    if packages:
        from importlib.metadata import distributions
        with tempfile.TemporaryDirectory() as stage:
            constraints=Path(stage)/'constraints.txt'
            constraints.write_text('\n'.join(sorted({f"{d.metadata['Name']}=={d.version}" for d in distributions() if d.metadata.get('Name')})),encoding='utf-8')
            cmd=[sys.executable,'-m','pip','install'] if importlib.util.find_spec('pip') else ['uv','pip','install','--python',sys.executable]
            subprocess.run(cmd+['-c',str(constraints)]+packages,check=True,timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        import importlib
        importlib.invalidate_caches()
    dependencies(sface=sface)


def verify(root, smoke=False):
    found=installed_paths(root)
    if not found: raise ValueError('Missing or invalid visual model files; run INSTALL_VISUAL_SPEAKER.bat.')
    torch, cv2, _=dependencies()
    model,repo,weights=found
    net=cv2.FaceDetectorYN.create(model,'',(320,320),0.85,0.3,100,cv2.dnn.DNN_BACKEND_OPENCV,cv2.dnn.DNN_TARGET_CPU)
    import numpy as np
    output=net.detect(np.zeros((320,320,3),np.uint8))
    if not isinstance(output,tuple) or len(output)!=2: raise ValueError('Unexpected YuNet detect output')
    result={'paths':found,'torch':torch.__version__,'opencv':cv2.__version__,'yunet_sha256':SHA,'weights_sha256':hashlib.sha256(Path(weights).read_bytes()).hexdigest(),'asd_smoke':False}
    if smoke:
        from .visual_active_speaker import LightASDCPU
        backend=LightASDCPU(repo,weights)
        pcm=(.05*np.sin(np.arange(25600)*.1)).astype(np.float32)
        scores=np.asarray(backend(np.zeros((40,112,112),np.uint8),pcm))
        if scores.shape!=(40,) or not np.isfinite(scores).all(): raise ValueError('ASD smoke output invalid')
        result['asd_smoke']=True
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['install','verify']); p.add_argument('--root',default='.')
    p.add_argument('--smoke',action='store_true',help='Explicitly execute trusted upstream code on synthetic inputs')
    p.add_argument('--sface',action='store_true',help='Install or verify optional SFace CPU model')
    p.add_argument('--diagnose',action='store_true',help='Inspect active Python and OpenCV APIs without downloading or changing packages')
    a=p.parse_args()
    try:
        if a.diagnose:
            info=environment_info(); print(json.dumps(info,ensure_ascii=False,indent=2))
            return 0 if info.get('sface_api' if a.sface else 'yunet_api') else 1
        if a.action=='install':
            install_dependencies(sface=a.sface); model,repo,weights=paths(a.root); fetch_yunet(model); install_repo(repo,weights)
            if a.sface: fetch_sface(sface_path(a.root))
        if a.sface:
            dependencies(sface=True)
        result=verify(a.root,a.smoke)
        result['environment']=environment_info()
        if a.sface: result['sface']=verify_sface(a.root)
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except Exception as exc:
        print(f'[ERROR] {exc}',file=sys.stderr); return 1


if __name__=='__main__': raise SystemExit(main())
