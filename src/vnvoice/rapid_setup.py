"""Explicit, checksum-verified local RapidOCR provisioning."""
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile

ROOT = Path(os.environ.get("VNVOICE_PORTABLE_ROOT") or Path(__file__).resolve().parents[2])/'models/video_ocr'
BASE = 'https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5/'
MODELS = {
 'det.onnx': ('det/ch_PP-OCRv5_det_mobile.onnx','4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae'),
 'rec.onnx': ('rec/ch_PP-OCRv5_rec_mobile.onnx','5825fc7ebf84ae7a412be049820b4d86d77620f204a041697b0494669b1742c5'),
 'cls.onnx': ('cls/ch_PP-LCNet_x0_25_textline_ori_cls_mobile.onnx','54379ae5174d026780215fc748a7f31910dee36818e63d49e17dc598ecc82df7'),
}

def valid(path, digest):
    if not path.is_file(): return False
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()==digest

def check_local(root=ROOT):
    root=Path(root)
    if importlib.util.find_spec('rapidocr') is None:
        raise RuntimeError('Thiếu RapidOCR. Chạy INSTALL_RAPIDOCR.bat trước.')
    missing=[name for name in MODELS if not (root/name).is_file() or not (root/name).stat().st_size]
    if missing: raise RuntimeError('Thiếu model: '+', '.join(missing)+'. Chọn Chuẩn bị OCR hoặc chạy INSTALL_RAPIDOCR.bat.')
    bad=[name for name,(_,digest) in MODELS.items() if not valid(root/name,digest)]
    if bad: raise RuntimeError('Model OCR sai SHA-256: '+', '.join(bad)+'. Chạy INSTALL_RAPIDOCR.bat để sửa.')
    return root

def prepare_rapid(root=ROOT, *, offline=False, progress=None, cancel=None):
    from .secure_http import urlopen
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    offline=offline or os.getenv('VNVOICE_INSTALL_OFFLINE')=='1' or os.getenv('UV_OFFLINE','').lower() in ('1','true')
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng tải OCR')
    if importlib.util.find_spec('rapidocr') is None: raise RuntimeError('Chạy INSTALL_RAPIDOCR.bat để cài thư viện trước.')
    for i,(name,(remote,digest)) in enumerate(MODELS.items()):
        check(); target=root/name
        if not valid(target,digest):
            if offline: raise RuntimeError('Model thiếu hoặc sai checksum: '+name)
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                stage=Path(tmp)/name
                with urlopen(BASE+remote,timeout=60) as response, stage.open('wb') as out:
                    total=0
                    while chunk:=response.read(262144):
                        check(); total+=len(chunk)
                        if total>200_000_000: raise ValueError('Model quá lớn')
                        out.write(chunk)
                if not valid(stage,digest): raise RuntimeError('SHA-256 không khớp: '+name)
                check(); os.replace(stage,target)
        if progress: progress(i+1,len(MODELS)+1,'OCR model: '+name)
    from .video_ocr import rapid_reader
    import numpy as np
    rapid_reader(root)(np.full((64,256),255,dtype=np.uint8))
    if progress: progress(4,4,'RapidOCR đã khởi tạo')
    return str(root)

def main():
    p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');a=p.parse_args()
    try: print(prepare_rapid(offline=a.offline))
    except Exception as e: print(e);return 1
    return 0
if __name__=='__main__': raise SystemExit(main())


def check_server(root=ROOT/'server'):
    root=Path(root)
    if importlib.util.find_spec('rapidocr') is None: raise RuntimeError('Cần INSTALL_RAPIDOCR.bat')
    missing=[n for n in ('det.onnx','rec.onnx','cls.onnx') if not (root/n).is_file() or not (root/n).stat().st_size]
    if missing: raise RuntimeError('Thiếu model PP-OCRv5 Server tại '+str(root)+': '+', '.join(missing))
    return root
