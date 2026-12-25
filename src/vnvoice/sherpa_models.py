"""Explicit, resumable installation of official Sherpa model assets."""
import os, json, tarfile, shutil, urllib.request, urllib.error, tempfile
from pathlib import Path
from .secure_http import urlopen
BASE='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
SEG=BASE+'speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2'
EMB=BASE+'speaker-recongition-models/3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx'

def config_file():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.config')))/'VNVoice'/'sherpa.json'

def model_root():
    override=os.environ.get('VNVOICE_SHERPA_MODEL_DIR')
    if override: return Path(override).expanduser().resolve()
    try: return Path(json.loads(config_file().read_text(encoding='utf-8'))['directory']).expanduser().resolve()
    except (OSError, ValueError, KeyError, TypeError):
        return Path(os.environ.get('VNVOICE_PORTABLE_ROOT', str(Path(__file__).resolve().parents[2])))/'models'/'sherpa_onnx'

def set_root(directory):
    if not str(directory).strip(): raise ValueError('Chưa chọn thư mục model')
    root=Path(directory).expanduser().resolve(); root.mkdir(parents=True,exist_ok=True)
    p=config_file(); p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        json.dump({'directory':str(root)},f); temp=Path(f.name)
    temp.replace(p)
    return root

def missing(root=None):
    root=Path(root or model_root())
    return [name for name in ('segmentation.onnx','embedding.onnx') if not (root/name).is_file() or (root/name).stat().st_size < 1024]

def require_models(root=None):
    root=Path(root or model_root()); absent=missing(root)
    if absent: raise RuntimeError('Thiếu model Sherpa: '+', '.join(absent)+'\nVào Cài đặt → Sherpa-ONNX → Tải model.\n'+str(root))
    return root

def download(url, target, progress=None, cancel=None):
    offset=target.stat().st_size if target.exists() else 0
    req=urllib.request.Request(url,headers={'Range':f'bytes={offset}-'} if offset else {})
    try: response=urlopen(req,timeout=30)
    except urllib.error.HTTPError as e:
        if e.code!=416 or not offset: raise
        response=urlopen(url,timeout=30); offset=0
    with response as r:
        append=offset and r.status==206 and r.headers.get('Content-Range','').startswith(f'bytes {offset}-')
        if r.status==206 and not append: raise IOError('Máy chủ trả về vùng tải không hợp lệ')
        if not append: offset=0
        length=int(r.headers.get('Content-Length') or 0); total=offset+length if length else 0
        with target.open('ab' if append else 'wb') as f:
            done=offset
            while True:
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng tải; có thể tiếp tục')
                block=r.read(262144)
                if not block: break
                f.write(block); done+=len(block)
                if progress: progress(done,total,target.name)
        if total and done!=total: raise IOError('Tải chưa đủ dữ liệu')

def install(variant='fp32', progress=None, cancel=None):
    if variant not in ('fp32','int8'): raise ValueError('Model không hợp lệ')
    root=model_root(); root.mkdir(parents=True,exist_ok=True)
    archive=root/'segmentation.tar.bz2.part'; emb=root/'embedding.onnx.part'
    download(SEG,archive,progress,cancel); download(EMB,emb,progress,cancel)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        seg=Path(tmp)/'segmentation.onnx'
        name='model.int8.onnx' if variant=='int8' else 'model.onnx'
        with tarfile.open(archive,'r:bz2') as tar:
            members=[m for m in tar.getmembers() if m.isfile() and Path(m.name).name==name]
            if len(members)!=1: raise RuntimeError('Không tìm thấy model '+name)
            with tar.extractfile(members[0]) as src, seg.open('wb') as dst: shutil.copyfileobj(src,dst)
        import sherpa_onnx as s
        config=s.OfflineSpeakerDiarizationConfig(segmentation=s.OfflineSpeakerSegmentationModelConfig(pyannote=s.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(seg)),num_threads=1,provider='cpu'),embedding=s.SpeakerEmbeddingExtractorConfig(model=str(emb),num_threads=1,provider='cpu'),clustering=s.FastClusteringConfig(num_clusters=-1,threshold=0.5))
        if not config.validate(): raise RuntimeError('Model không tương thích')
        engine=s.OfflineSpeakerDiarization(config); del engine
        seg.replace(root/'segmentation.onnx'); emb.replace(root/'embedding.onnx')
    archive.unlink(missing_ok=True)
    return str(root)
