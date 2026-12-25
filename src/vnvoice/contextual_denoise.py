"""Conservative stationary-background estimate from two source flanks.

A VAD-negative flank is not proof of silence; require independent spectral
agreement, keep a nonzero soft gain floor, never change source/time geometry.
"""
import numpy as np

def contextual_view(stream,a,b,*,cancel=None):
    from .speech_first import check
    from .dialogue_recovery import _pcm
    from .acoustic_rescue import vad_support, level_view, distinct, acoustic_hint
    check(cancel)
    end=stream.getnframes()//16
    raw=_pcm(stream,a*16,b*16)
    # Need sufficient context on BOTH sides; no zero padding from file edges.
    if a>=400 and end-b>=400 and 200<=b-a<=25000 and raw.any():
        left=_pcm(stream,(a-400)*16,a*16)
        right=_pcm(stream,b*16,(b+400)*16)
        # Fast spectral preflight before spending two VAD evaluations.
        route='two_flank_background'
        try:
            processed=coherent_background(raw,left,right)
            if distinct(raw,processed):
                route='two_flank_coherent_tone'
            else:processed=attenuate(raw,left,right)
        except ImportError:processed=raw
        if (distinct(raw,processed) and
                vad_support(left,a-400,(a-400,a),cancel) is False and
                vad_support(right,b,(b,b+400),cancel) is False):
            return processed,route
    if raw.any() and acoustic_hint(raw)=='quiet':
        view=level_view(raw)
        if distinct(raw,view):return view,'quiet_gain'
    return raw,'raw'

def attenuate(audio,left,right):
    from scipy.signal import stft,istft
    x,l,r=[np.asarray(v,dtype=np.float32) for v in (audio,left,right)]
    if any(v.ndim!=1 or len(v)<1024 or not np.isfinite(v).all() or not np.any(v) for v in (x,l,r)):return x
    if np.max(np.abs(x))>=.98:return x
    def spectrum(v):
        _,_,z=stft(v,fs=16000,nperseg=512,noverlap=384,boundary=None,padded=False)
        return np.median(np.abs(z)**2,axis=1)
    p,q=spectrum(l),spectrum(r)
    ps,qs=float(p.sum()),float(q.sum())
    if not ps or not qs or not .5<=ps/qs<=2.:return x
    # Require spectral similarity in power and frequency distribution.
    similarity=float(np.dot(p,q)/max(float(np.linalg.norm(p)*np.linalg.norm(q)),1e-16))
    if similarity<.90:return x
    noise=np.minimum(p,q)[:,None]
    _,_,z=stft(x,fs=16000,nperseg=512,noverlap=384,boundary='zeros',padded=True)
    power=np.abs(z)**2
    # Soft Wiener-style power subtraction: max attenuation ~14 dB, no hard mute.
    gain=np.sqrt(np.clip(1.-1.8*noise/np.maximum(power,1e-12),.20**2,1.))
    _,y=istft(gain*z,fs=16000,nperseg=512,noverlap=384,boundary=True)
    y=y[:len(x)].astype(np.float32)
    if len(y)!=len(x) or not np.isfinite(y).all() or np.linalg.norm(y)<.2*np.linalg.norm(x):return x
    return y

def proposed_start(token_starts,raw_spans,filtered_spans,a,b,lo,hi):
    """Provisional start only: token start plus two local speech onsets.
    Inputs are source-local ms. Never infer an end from a token start.
    """
    import math
    from .asr_word_evidence import finite_number
    if not all(type(v) is int for v in (a,b,lo,hi)) or not 0<=a<=lo<hi<=b:return lo
    if not all(isinstance(v,(list,tuple)) and v for v in (token_starts,raw_spans,filtered_spans)):return lo
    if not all(finite_number(t) and 0<=t<=b-a for t in token_starts):return lo
    if any(y<x for x,y in zip(token_starts,token_starts[1:])):return lo
    for spans in (raw_spans,filtered_spans):
        if not all(isinstance(p,(list,tuple)) and len(p)==2 and
                   all(finite_number(v) for v in p) and 0<=p[0]<p[1]<=b-a for p in spans):return lo
        if any(y>x2 for (_,y),(x2,_) in zip(spans,spans[1:])):return lo
    first=token_starts[0]
    x,y=raw_spans[0][0],filtered_spans[0][0]
    if max(first,x,y)-min(first,x,y)>100:return lo
    # Earliest agreeing onset minus an 80ms guard; restrict to modest trims.
    start=a+max(0,math.floor(min(first,x,y)-80))
    if 120<=start-lo<=500 and hi-start>=200:return start
    return lo

def corroborated_start(observed,text,raw,filtered,a,b,lo,hi,*,cancel=None):
    from .asr_recovery import _norm
    try:
        tokens=list(getattr(observed,'tokens',()) or ())
        stamps=list(getattr(observed,'timestamps',()) or ())
        if not tokens or len(tokens)!=len(stamps) or len(tokens)>4096:return lo
        if _norm(''.join(tokens).replace('▁',' '))!=_norm(text):return lo
        from faster_whisper.vad import VadOptions,get_speech_timestamps
        from .speech_evidence import detect_spans
        options=VadOptions(threshold=.30,min_speech_duration_ms=90,min_silence_duration_ms=120,speech_pad_ms=0)
        def spans(x):
            return [(s/16,e/16) for s,e in detect_spans(get_speech_timestamps,x,options,16000,cancel=cancel)]
        return proposed_start([s*1000 for s in stamps],spans(raw),spans(filtered),a,b,lo,hi)
    except InterruptedError:raise
    except (ImportError,RuntimeError,TypeError,ValueError,AttributeError):return lo

def coherent_background(audio,left,right):
    """Subtract stable periodic interference predicted from *outside* the cue.

    Fit left and right independently at absolute sample coordinates. Require
    matching frequency, phase and amplitude; never fit through the speech
    core. A bounded alternate, not music separation or evidence of speech.
    """
    from scipy.signal import find_peaks
    x,l,r=[np.asarray(v,dtype=np.float32) for v in (audio,left,right)]
    if any(v.ndim!=1 or not np.isfinite(v).all() or not np.any(v) for v in (x,l,r)):return x
    if not 3200<=len(x)<=48000 or len(l)!=6400 or len(r)!=6400:return x
    if any(np.max(np.abs(v))>=.98 for v in (x,l,r)):return x
    lp,rp=float(np.mean(l*l)),float(np.mean(r*r))
    if min(lp,rp)<1e-7 or not .5<=lp/rp<=2:return x
    size=65536
    def spec(v):return np.abs(np.fft.rfft(v*np.hanning(len(v)),n=size))
    ls,rs=spec(l),spec(r)
    # Use a conservative lower frequency limit; DC and near-Nyquist excluded.
    kmin,kmax=int(100*size/16000),int(5500*size/16000)
    peaks,_=find_peaks(ls[kmin:kmax],distance=round(25*size/16000))
    peaks=sorted((int(k+kmin) for k in peaks),key=lambda k:-ls[k])[:4]
    def freq(s,k):
        a,b,c=np.log(np.maximum(s[k-1:k+2],1e-30))
        d=.5*(a-c)/(a-2*b+c) if a-2*b+c<0 else 0.
        return (k+np.clip(d,-.5,.5))*16000/size
    # t=0 at the beginning of the core. Right flank phase includes its offset.
    tl=np.arange(-len(l),0,dtype=np.float64)/16000
    tr=np.arange(len(x),len(x)+len(r),dtype=np.float64)/16000
    tx=np.arange(len(x),dtype=np.float64)/16000
    def basis(t,f):
        q=t*(2*np.pi*f)
        return np.column_stack((np.sin(q),np.cos(q)))
    predicted=np.zeros(len(x),dtype=np.float64)
    lsum=np.zeros(len(l),dtype=np.float64);rsum=np.zeros(len(r),dtype=np.float64)
    for k in peaks:
        j=k-2+int(np.argmax(rs[k-2:k+3]))
        fl,fr=freq(ls,k),freq(rs,j)
        if abs(fl-fr)>.15:continue
        f=(fl+fr)/2
        lb,rb=basis(tl,f),basis(tr,f)
        lc=np.linalg.lstsq(lb,l,rcond=None)[0];rc=np.linalg.lstsq(rb,r,rcond=None)[0]
        la,ra=np.linalg.norm(lc),np.linalg.norm(rc)
        # Significant on both flanks, stable amplitude and phase.
        if min(la,ra)**2/2<.045*max(lp,rp) or np.linalg.norm(lc-rc)>.22*max(la,ra):continue
        coef=(lc+rc)*.5
        predicted+=basis(tx,f)@coef;lsum+=lb@coef;rsum+=rb@coef
    if not predicted.any():return x
    if np.mean((l-lsum)**2)>.75*lp or np.mean((r-rsum)**2)>.75*rp:return x
    y=x-predicted*.90  # retain a conservative residual of the inferred tone
    energy=float(np.linalg.norm(x))
    if not np.isfinite(y).all() or np.max(np.abs(y))>=.98 or not .10*energy<=np.linalg.norm(y)<=energy*1.05:return x
    return y.astype(np.float32)
