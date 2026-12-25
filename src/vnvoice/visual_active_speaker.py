"""Opt-in Light-ASD CPU experiment using user-supplied trusted upstream source.
No identities, voice assignment or calibrated probabilities are inferred.
"""
from pathlib import Path
import hashlib
import importlib
import io
import sys


def face_crop(frame, box):
    import cv2
    h,w=frame.shape[:2]; x,y,bw,bh=box
    a=max(0,round(x*w)); b=max(0,round(y*h)); c=min(w,round((x+bw)*w)); d=min(h,round((y+bh)*h))
    if min(c-a,d-b)<48: return None
    return cv2.resize(cv2.cvtColor(frame[b:d,a:c],cv2.COLOR_BGR2GRAY),(112,112))


def prepare_audio(pcm, frames, mfcc):
    import numpy as np
    if pcm is None or len(pcm)!=frames*640 or not np.isfinite(pcm).all(): return None
    # Match upstream training frontend (int16, 25 ms window, 10 ms hop, 4T rows).
    audio=np.rint(np.clip(pcm,-1,32767/32768)*32768).astype(np.int16)
    if not np.any(audio): return None
    features=np.asarray(mfcc(audio,16000,numcep=13,winlen=.025,winstep=.010),dtype=np.float32)
    if features.ndim!=2 or features.shape[1]!=13 or not len(features) or not np.isfinite(features).all(): return None
    target=frames*4
    if len(features)<target:
        if target-len(features)>3: return None
        features=np.pad(features,((0,target-len(features)),(0,0)),mode='wrap')
    return np.ascontiguousarray(features[:target])


class LightASDCPU:
    """Local-only backend. Import only explicitly chosen, trusted official code."""
    def __init__(self, repo, weights):
        import torch
        from python_speech_features import mfcc
        repo=Path(repo).resolve(strict=True); weights=Path(weights).resolve(strict=True)
        if not (repo/'model'/'Model.py').is_file(): raise ValueError('Missing Light-ASD model/Model.py')
        if not weights.is_file() or not 0<weights.stat().st_size<=128*1024*1024: raise ValueError('Invalid Light-ASD weights size')
        if any(k=='model' or k.startswith('model.') for k in sys.modules): raise RuntimeError('Light-ASD import namespace occupied; use standalone CLI')
        weight_data=weights.read_bytes()
        self.model_sha256=hashlib.sha256(weight_data).hexdigest()
        sys.path.insert(0,str(repo))
        try:
            module=importlib.import_module('model.Model')
            if not Path(module.__file__).resolve().is_relative_to(repo): raise RuntimeError('Unexpected Light-ASD module origin')
            self.model=module.ASD_Model().cpu().eval()
        finally:
            sys.path.remove(str(repo))
            # Namespace was verified empty before import. Clear only modules
            # introduced under the upstream model package so repeated reviews
            # do not fail with an occupied namespace.
            for key in tuple(sys.modules):
                if key == 'model' or key.startswith('model.'):
                    sys.modules.pop(key, None)
        self.head=torch.nn.Linear(128,2).cpu().eval()
        # Do not instantiate upstream ASD training wrapper, which initializes CUDA.
        state=torch.load(io.BytesIO(weight_data),map_location='cpu',weights_only=True)
        if not isinstance(state,dict): raise ValueError('Expected official Light-ASD state_dict')
        normalized={k.removeprefix('module.'):v for k,v in state.items()}
        if len(normalized)!=len(state): raise ValueError('Duplicate checkpoint keys')
        self.model.load_state_dict({k[6:]:v for k,v in normalized.items() if k.startswith('model.')},strict=True)
        self.head.load_state_dict({k[10:]:v for k,v in normalized.items() if k.startswith('lossAV.FC.')},strict=True)
        self.torch=torch; self.mfcc=mfcc

    def __call__(self, frames, pcm):
        import numpy as np
        audio=prepare_audio(pcm,len(frames),self.mfcc)
        if audio is None: return None
        torch=self.torch
        with torch.inference_mode():
            a=self.model.forward_audio_frontend(torch.from_numpy(audio[None]))
            v=self.model.forward_visual_frontend(torch.from_numpy(np.asarray(frames,dtype=np.float32)[None]))
            logits=self.head(self.model.forward_audio_visual_backend(a,v))
            return logits[:,1].cpu().numpy()


def inspect_asd(rows, pcm, lo, hi, step_ms, backend, budget, cancel=None):
    """Only complete, dense, scene-local tracks; missing inputs never become negative labels."""
    import numpy as np
    import time
    from collections import defaultdict
    result=dict(status='insufficient_evidence',calls=0,seconds=0.,tracks=[])
    # Fixed 1.6s context; strict timestamp guard (not a validated AV origin check).
    if step_ms!=40 or hi-lo!=1600 or len(rows)!=40 or pcm is None or np.shape(pcm)!=(25600,) or not np.isfinite(pcm).all(): return result
    tracks=defaultdict(list)
    expected = None
    for i,row in enumerate(rows):
        if row['status'] not in ('face_present','no_face_detected') or row['actual_ms'] is None or not np.isfinite(row['actual_ms']) or abs(row['actual_ms']-(lo+i*40))>10 or len(row['faces'])>8: return result
        ids = {f['tracklet'] for f in row['faces']}
        if expected is None: expected = ids
        if ids != expected or len(ids) != len(row['faces']):
            result['status']='incomplete_visual_competitors'; return result
        for f in row['faces']:
            crop=f.get('_asd_crop')
            if crop is None or np.shape(crop)!=(112,112) or not np.isfinite(crop).all():
                result['status']='incomplete_visual_competitors'; return result
            tracks[f['tracklet']].append((i,crop))
    candidates=[(key,items) for key,items in sorted(tracks.items()) if [i for i,c in items]==list(range(40))]
    if not candidates: return result
    # Do not compare partial sets of faces after budget exhaustion.
    if len(candidates)>budget:
        result['status']='budget_deferred'; return result
    for key,items in candidates:
        if cancel and cancel():
            result['status']='cancelled'; return result
        start=time.perf_counter(); result['calls']+=1
        scores=backend(np.stack([c for i,c in items]),pcm)
        result['seconds']+=time.perf_counter()-start
        if scores is None: continue
        scores=np.asarray(scores,dtype=float)
        if scores.shape!=(40,) or not np.isfinite(scores).all(): raise ValueError('Invalid Light-ASD output shape or values')
        result['tracks'].append(dict(tracklet=key,raw_logits=scores.tolist(),mean_logit=float(scores.mean())))
    if result['tracks']: result['status']='experimental_scores'
    return result
