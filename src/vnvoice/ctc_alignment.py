"""Optional local character CTC alignment. Explicit model contract; no downloads.
Only accept complete, acoustically supported paths inside non-overlapping windows.
"""
import json
import math
import unicodedata
from pathlib import Path
from dataclasses import replace
import numpy as np


def text_tokens(text):
    return [c for c in unicodedata.normalize('NFC', text) if not c.isspace() and not unicodedata.category(c).startswith('P')]


def align_logits(logits, ids, blank, *, min_token_prob=.35):
    """Viterbi CTC with explicit blank transitions and repeated-token separation.
    Returns first/last occupied token frames (exclusive end), or None.
    """
    x = np.asarray(logits)
    if not math.isfinite(min_token_prob) or not 0 < min_token_prob <= 1: return None
    if x.ndim != 2 or not ids or len(ids)>256 or not 0<=blank<x.shape[1] or any(i==blank or not 0<=i<x.shape[1] for i in ids): return None
    t,v=x.shape; n=2*len(ids)+1
    if t<len(ids)+sum(a==b for a,b in zip(ids,ids[1:])): return None
    if not t or t*n>2_000_000 or t*v>12_000_000 or not np.isfinite(x).all(): return None
    x=x.astype(np.float64,copy=True)
    x-=x.max(axis=1,keepdims=True); x-=np.log(np.exp(x).sum(axis=1,keepdims=True))
    labels=np.full(n,blank,dtype=int); labels[1::2]=ids
    skip=np.zeros(n,dtype=bool); skip[3::2]=labels[3::2]!=labels[1:-2:2]
    prev=np.full(n,-np.inf); prev[0]=0
    back=np.zeros((t,n),dtype=np.int8)
    # Reuse work buffers; strict comparisons preserve stay/advance/skip tie order.
    curr=np.empty_like(prev)
    take=np.empty(n,dtype=bool)
    for k in range(t):
        np.copyto(curr,prev)
        np.greater(prev[:-1],curr[1:],out=take[1:])
        np.copyto(curr[1:],prev[:-1],where=take[1:])
        back[k,1:][take[1:]]=1
        np.greater(prev[:-2],curr[2:],out=take[2:])
        np.logical_and(take[2:],skip[2:],out=take[2:])
        np.copyto(curr[2:],prev[:-2],where=take[2:])
        back[k,2:][take[2:]]=2
        curr+=x[k,labels]
        prev,curr=curr,prev
    state=n-1 if prev[-1]>=prev[-2] else n-2
    if not np.isfinite(prev[state]): return None
    positions=[[] for _ in ids]
    for k in range(t-1,-1,-1):
        if state%2: positions[state//2].append(k)
        state-=int(back[k,state])
    if any(not p or float(np.exp(x[p,ids[i]]).max())<min_token_prob for i,p in enumerate(positions)): return None
    return min(positions[0]),max(positions[-1])+1


def require_model(folder):
    folder=Path(folder)
    for name in ('alignment.json','model.onnx'):
        p=folder/name
        if not p.is_file() or not p.stat().st_size:
            raise RuntimeError(f'Thiếu model CTC cục bộ: {p}. Chọn chế độ Cân bằng hoặc cài bộ ONNX tương thích.')
    return folder


class LocalCTC:
    def __init__(self, folder):
        from .resource_runtime import cpu_budget
        import onnxruntime as ort
        folder=require_model(folder); cfg=json.loads((folder/'alignment.json').read_text(encoding='utf-8'))
        if cfg.get('sample_rate')!=16000 or cfg.get('language')!='zh': raise ValueError('Model alignment cần tiếng Trung PCM 16 kHz')
        self.vocab=cfg['vocab']; self.blank=int(cfg['blank_id']); self.stride=int(cfg['frame_stride_samples']); self.offset=int(cfg.get('frame_offset_samples',0)); self.normalize=cfg.get('normalize',False)
        if not 80<=self.stride<=1600 or not 0<=self.offset<=1600 or not isinstance(self.normalize,bool) or not isinstance(self.vocab,dict): raise ValueError('Cấu hình CTC không hợp lệ')
        if self.blank<0 or not self.vocab or any(type(i) is not int or i<0 or i==self.blank for i in self.vocab.values()):
            raise ValueError('Bảng token CTC không hợp lệ')
        opts=ort.SessionOptions(); opts.intra_op_num_threads=cpu_budget(4); opts.inter_op_num_threads=1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session=ort.InferenceSession(str(folder/'model.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
        inputs=self.session.get_inputs(); outputs=self.session.get_outputs()
        if len(inputs)!=1 or len(outputs)!=1 or inputs[0].type!='tensor(float)': raise ValueError('Model CTC cần một input float32 [1,N] và một output logits [1,T,V]')
        self.input=inputs[0].name; self.output=outputs[0].name
    def __call__(self, pcm, text):
        tokens=text_tokens(text)
        if not tokens or any(c not in self.vocab for c in tokens): return None
        x=np.asarray(pcm,dtype=np.float32)
        if self.normalize: x=(x-x.mean())/max(float(x.std()),1e-7)
        logits=self.session.run([self.output],{self.input:x[None,:]})[0]
        if logits.ndim!=3 or logits.shape[0]!=1: raise ValueError('Output CTC không đúng định dạng')
        # Reject incompatible frame stride instead of silently stretching timestamps.
        if abs(len(x)-(logits.shape[1]*self.stride+self.offset))>max(2*self.stride,640): return None
        result=align_logits(logits[0], [self.vocab[c] for c in tokens], self.blank)
        if result is None: return None
        return tuple(round((self.offset+i*self.stride)/16) for i in result)


def refine_ctc(cues, wav, aligner, *, cancel=None, progress=None, selected=None, margins=None, report=None):
    import soundfile as sf
    cues=list(cues); out=list(cues); accepted=0
    selected=None if selected is None else set(selected)
    outcomes = {}
    if report is not None:
        report.update(outcomes=outcomes, completed=False)
    with sf.SoundFile(str(wav)) as f:
        if f.samplerate!=16000 or f.channels!=1: raise ValueError('Alignment cần WAV mono 16 kHz')
        length=len(f)//16
        # Bound context windows in chronological order, including
        # already accepted left-hand boundaries. Preserve original row order.
        order=sorted(range(len(cues)),key=lambda i:(cues[i].start_ms,cues[i].end_ms,i))
        previous_end=0
        for k,i in enumerate(order):
            c=cues[i]
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy alignment')
            left,right=(margins or {}).get(i,(500,500))
            left=max(500,min(1500,int(left))); right=max(500,min(1200,int(right)))
            lo=max(0,c.start_ms-left,previous_end)
            hi=min(length,c.end_ms+right,cues[order[k+1]].start_ms if k+1<len(order) else length)
            updated=c
            status="ineligible_window"
            if not c.karaoke and c.text.strip() and (selected is None or i in selected) and 100<=hi-lo<=12000 and c.start_ms>=lo and c.end_ms<=hi:
                f.seek(lo*16); pcm=f.read((hi-lo)*16,dtype='float32')
                if len(pcm)!=(hi-lo)*16: raise ValueError('PCM alignment bị cắt cụt')
                from .inference_director import BudgetExhausted
                status="no_path"
                try: bounds=aligner(pcm,c.text)
                except BudgetExhausted:
                    bounds=None; status="budget_deferred"
                if bounds is not None:
                    status="invalid_bounds"
                    if isinstance(bounds,(tuple,list)) and len(bounds)==2 and all(isinstance(x,(int,np.integer)) and not isinstance(x,(bool,np.bool_)) for x in bounds):
                        a,b=(lo+int(x) for x in bounds)
                        if lo<=a<b<=hi and b-a>=80 and abs(a-c.start_ms)<=left and abs(b-c.end_ms)<=right and a>=previous_end:
                            updated=replace(c,start_ms=a,end_ms=b); accepted+=1
                            status="confirmed" if updated==c else "changed"
            if report is not None and (selected is None or i in selected):
                outcomes[i]=dict(status=status, before_ms=[c.start_ms,c.end_ms], after_ms=[updated.start_ms,updated.end_ms])
            out[i]=updated
            previous_end=max(previous_end,updated.end_ms)
            if progress: progress(850+round(130*(k+1)/max(1,len(cues))),1000,f'CTC alignment · {accepted}/{k+1} đủ bằng chứng')
    if report is not None:
        report["completed"]=True
    return out


def summarize_outcomes(report, cues):
    """Distinguish completed CTC results from rolled-back or partial attempts.

    Confirmation is a model result, not independently measured timing accuracy.
    Called before insertions can change cue indices.
    """
    from collections import Counter
    rows=[]
    for i,r in report.get('outcomes',{}).items():
        status=r['status']
        if status in ('changed','confirmed'):
            if not report.get('completed'):
                status='stage_incomplete'
            elif i>=len(cues) or [cues[i].start_ms,cues[i].end_ms]!=r['after_ms']:
                status='reverted'
        rows.append(dict(row=i,**r,final_status=status))
    return dict(completed=bool(report.get('completed')),counts=dict(Counter(r['final_status'] for r in rows)),rows=rows)
