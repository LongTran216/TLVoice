"""Bounded acoustic evidence; not an emotion classifier or a calibrated VAD."""
import numpy as np


def acoustic_features(samples, rate=16000, cancel=None):
    x=np.asarray(samples,dtype=np.float32)
    if x.ndim!=1 or rate!=16000 or not len(x) or not np.isfinite(x).all():
        raise ValueError('Cần âm thanh mono 16 kHz hợp lệ')
    # 20 ms energy frames; partial frame intentionally excluded.
    n=len(x)//320
    if not n: return dict(duration_ms=round(len(x)/16),rms_dbfs=None,active_ratio=0.,pause_ms=0,pitch_hz=None,pitch_range_st=None,pitch_samples=0)
    frames=x[:n*320].reshape(n,320)
    energy=np.sqrt(np.mean(frames.astype(np.float64)**2,axis=1))
    active=energy>=max(.003,float(np.quantile(energy,.9))*.12)
    # Internal low-energy runs >= 120 ms; exclude leading/trailing silence.
    ix=np.flatnonzero(active); pause=0
    if len(ix):
        gaps=np.diff(ix)-1; pause=int(gaps[gaps>=6].sum()*20)
    pitches=[]
    # Decimated autocorrelation on 40ms frames, at most 150 samples per cue.
    starts=np.arange(0,max(0,len(x)-640+1),640)
    if len(starts)>150: starts=starts[np.linspace(0,len(starts)-1,150,dtype=int)]
    for a in starts:
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phân tích')
        z=x[a:a+640].reshape(-1,2).mean(axis=1).astype(np.float64); z-=z.mean()
        if np.sqrt(np.mean(z*z))<.004: continue
        ac=np.correlate(z,z,mode='full')[len(z)-1:]; ac/=max(ac[0],1e-12)
        peaks=np.arange(16,134); peaks=peaks[(ac[peaks]>ac[peaks-1])&(ac[peaks]>=ac[peaks+1])]
        if not len(peaks): continue
        best=float(max(ac[peaks])); good=peaks[ac[peaks]>=max(.6,best*.9)]
        if len(good): pitches.append(8000/float(good[0]))
    rms=float(np.sqrt(np.mean(x.astype(np.float64)**2)))
    return dict(duration_ms=round(len(x)/16),rms_dbfs=round(20*np.log10(max(rms,1e-9)),2),active_ratio=round(float(active.mean()),3),pause_ms=pause,pitch_hz=round(float(np.median(pitches)),1) if len(pitches)>=3 else None,pitch_range_st=round(float(12*np.log2(np.quantile(pitches,.9)/np.quantile(pitches,.1))),2) if len(pitches)>=3 else None,pitch_samples=len(pitches))


def speaker_profiles(rows):
    groups={}
    for row in rows:
        name=row.get('speaker'); f=row.get('acoustics')
        if name and f and row.get('event')=='speech' and row.get('emotion')=='neutral' and f['active_ratio']>=.4:
            groups.setdefault(name,[]).append(f)
    profiles={}
    for name,fs in groups.items():
        if len(fs)<3: continue
        pitches=[f['pitch_hz'] for f in fs if f['pitch_hz'] is not None]
        profiles[name]=dict(neutral_count=len(fs),rms_dbfs=round(float(np.median([f['rms_dbfs'] for f in fs])),2),pitch_hz=round(float(np.median(pitches)),1) if len(pitches)>=3 else None)
    for row in rows:
        p=profiles.get(row.get('speaker')); f=row.get('acoustics')
        if p and f:
            row['relative_energy_db']=round(f['rms_dbfs']-p['rms_dbfs'],2)
            if p['pitch_hz'] and f['pitch_hz']: row['relative_pitch_st']=round(float(12*np.log2(f['pitch_hz']/p['pitch_hz'])),2)
    return profiles
