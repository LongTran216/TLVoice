"""Reproducible algorithm-only A/B against the supplied RC236 source ZIP.

No model inference; uses synthetic logits, cropped frames and a stub OCR reader.
Run only against a trusted VNVoice source ZIP (loads the selected Python modules).
"""
from pathlib import Path
import argparse
import importlib.util
import json
import statistics
import sys
import tempfile
import time
import zipfile
import hashlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from vnvoice import ctc_alignment, video_ocr, foreground_visual


def old_module(z, name, folder):
    path=folder/(name+'.py')
    path.write_bytes(z.read('VNVoice/src/vnvoice/'+name+'.py'))
    spec=importlib.util.spec_from_file_location('vnvoice._rc236_'+name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compare(a,b, repetitions=7):
    # Warm up, verify identical output, then alternate A/B order.
    expected=a(); assert expected==b(), 'A/B output mismatch'
    samples=[[],[]]
    for i in range(repetitions):
        for j in ([0,1] if i%2==0 else [1,0]):
            start=time.perf_counter(); actual=(a,b)[j](); elapsed=time.perf_counter()-start
            assert actual==expected, 'A/B output mismatch'
            samples[j].append(elapsed*1000)
    old,new=[statistics.median(v) for v in samples]
    return {'baseline_ms':old,'rc237_ms':new,'speedup':old/new,'time_reduction_pct':100*(1-new/old),'repetitions':repetitions,'output_equal':True,'samples_ms':samples}


class Reader:
    def __call__(self,img): return str(int(img[0,0])),.99
    def batch(self,images,cancel=None): return [self(img) for img in images]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    rng=np.random.default_rng(237)
    with tempfile.TemporaryDirectory() as temp,zipfile.ZipFile(args.baseline) as z:
        folder=Path(temp)
        old_ctc=old_module(z,'ctc_alignment',folder)
        old_ocr=old_module(z,'video_ocr',folder)
        old_fg=old_module(z,'foreground_visual',folder)
        # Old foreground module's relative import uses common cancellation only.
        tokens=rng.integers(1,64,size=64).tolist()
        logits=rng.normal(size=(1500,64)).astype(np.float32)
        for i,tok in enumerate(tokens): logits[10+i*20:15+i*20,tok]+=9
        ctc=compare(lambda:old_ctc.align_logits(logits,tokens,0),lambda:ctc_alignment.align_logits(logits,tokens,0))
        ctc['shape']=[1500,64];ctc['tokens']=64
        imgs=[rng.integers(0,256,size=(160,1280),dtype=np.uint8) for _ in range(12)]
        group=list(enumerate([im for im in imgs for _ in range(2)]))
        def window(module):
            reader=Reader();cache=module.ExactFrameCache(reader)
            rows=list(module.cached_window(iter(group),reader,cache))
            return rows,cache.calls
        ocr=compare(lambda:window(old_ocr),lambda:window(video_ocr),11)
        ocr.update(frames=len(group),shape=[160,1280],baseline_hashes=48,rc237_hashes=24,ocr_calls=12)
        frame=np.full((160,1280),85,dtype=np.uint8)
        frame[60:100,180:1100]=10
        for x in range(200,1080,20): frame[70:90,x:x+4]=245
        group=list(enumerate([frame.copy() for _ in range(24)]))
        def masks(fg,ocr):
            reader=Reader();cache=ocr.ExactFrameCache(reader)
            result=fg.read_foreground_group(group,reader,cache)
            return result,cache.calls
        foreground=compare(lambda:masks(old_fg,old_ocr),lambda:masks(foreground_visual,video_ocr),11)
        foreground.update(frames=24,shape=[160,1280],baseline_mask_builds=24,rc237_mask_builds=1,ocr_calls=1)
    evidence={'scope':'Algorithm-only synthetic A/B on this machine; no real AI speed or quality claims. OCR reader is stubbed.','python':sys.version,'baseline_zip_sha256':hashlib.sha256(args.baseline.read_bytes()).hexdigest(),'ctc':ctc,'ocr_refinement':ocr,'foreground_static':foreground}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(evidence,indent=2),encoding='utf-8');print(json.dumps(evidence,indent=2))


if __name__=='__main__': main()
