"""RC142 bounded acoustic heuristics; no claim of speech/music separation."""
import math


def describe(audio):
    import numpy as np
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim != 1 or not x.size or not np.isfinite(x).all():
        return dict(kind='unknown', floor_db=-100., peak_db=-100., contrast_db=0.)
    # Exact digital silence has no acoustic evidence; avoid RMS/percentiles.
    if not np.any(x):
        return dict(kind='digital_silence', floor_db=-100., peak_db=-100., contrast_db=0.)
    # 20 ms RMS frames; include partial tail without padding bias.
    n=x.size//320
    rms=np.sqrt(np.mean(x[:n*320].reshape(n,320)**2,axis=1)) if n else np.empty(0)
    if n*320 < x.size:
        rms=np.append(rms,np.sqrt(np.mean(x[n*320:]**2)))
    floor,peak=np.percentile(rms,[20,90])
    db=lambda v: float(20*math.log10(max(float(v),1e-5)))
    lo,hi=db(floor),db(peak); contrast=hi-lo
    if np.mean(np.abs(x)>=.98)>.005: kind='clipped'
    elif hi < -38: kind='quiet'
    elif lo>-35 and contrast<12: kind='steady_energy'
    elif hi>-32 and contrast>=18: kind='dynamic'
    else: kind='uncertain'
    return dict(kind=kind,floor_db=round(lo,2),peak_db=round(hi,2),contrast_db=round(contrast,2))


def regional_beam(base, evidence):
    # Never reduce primary beam based on amplitude alone: it cannot prove intelligibility.
    return max(base,min(6,base+2)) if evidence['kind'] in ('quiet','clipped','steady_energy') else base


def quiet_islands(audio):
    """Find sustained quiet patches inside mixed-level PCM, not speech labels.

    100 ms frames, at least 200 ms, with a louder frame in the same window.
    Exclude near-zero noise floor; return sample offsets without changing PCM.
    """
    import numpy as np
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim!=1 or len(x)<3200 or not np.isfinite(x).all(): return []
    n=len(x)//1600
    frames=x[:n*1600].reshape(n,1600)
    # AC energy excludes constant offsets. Keep absolute RMS as a separate
    # guard so a large DC offset cannot qualify as a quiet island.
    rms=np.sqrt(np.mean(frames**2,axis=1))
    centered=frames-frames.mean(axis=1,keepdims=True)
    np.square(centered, out=centered)
    ac=np.sqrt(np.mean(centered,axis=1))
    if not len(ac) or float(ac.max())<.035: return []
    quiet=(ac>=.0015)&(rms<.012)&(ac<=float(ac.max())/5)
    edges=np.flatnonzero(np.diff(np.r_[False,quiet,False]))
    return [(int(a)*1600,int(b)*1600) for a,b in zip(edges[::2],edges[1::2]) if b-a>=2]


def rescue_regions(audio, spans, threshold, detect, cancel=None, *, background_report=None, reuse_exact=False):
    """Add only VAD-supported quiet gaps, with bounded extra compute per window.
    No existing detection is removed. Absolute sample positions preserved.
    """
    from .speech_first import check, union
    from .speech_preprocessing import conservative_gain
    import numpy as np
    if threshold<=.25: return [],0
    from .background_intelligence import profile, speech_band_view
    candidates=[]; pos=0
    for a,b in union(spans)+[(len(audio),len(audio))]:
        for lo in range(pos,a,4*16000):
            check(cancel)
            hi=min(a,lo+4*16000)
            if hi-lo<1600: continue
            sample=audio[lo:hi]
            evidence=describe(sample)
            if evidence['kind']=='quiet' and np.max(np.abs(sample))>=2/32768:
                candidates.append((1,evidence['contrast_db'],lo,hi,'quiet'))
            elif background_report is not None and evidence['kind'] not in ('digital_silence','unknown'):
                islands=quiet_islands(sample)
                if islands:
                    for u,v in islands:
                        candidates.append((2,(v-u)/16000,lo+u,lo+v,'local_quiet'))
                spectral=profile(sample)
                if spectral['kind']=='out_of_band':
                    candidates.append((0,spectral['outside_band_ratio'],lo,hi,'background'))
                elif evidence['kind']=='dynamic' or spectral['kind']=='variable_spectrum':
                    candidates.append((-1,evidence['contrast_db'],lo,hi,'dynamic'))
        pos=max(pos,b)
    added=[]; calls=0
    # Task-local, bounded by the three new calls. Only the built-in deterministic
    # rescue gate opts in. Relative spans can be projected onto identical PCM
    # at another absolute position; this is reuse, not independent evidence.
    exact_views={}
    # Up to 12 seconds per 60-second scan. Unchecked gaps remain eligible for recall audit.
    for _,score,lo,hi,kind in sorted(candidates,reverse=True):
        check(cancel)
        if calls >= 3: break
        # A successful rescue can already cover another candidate. Spend the
        # remaining budget on unresolved audio, not redundant VAD evidence.
        if any(a <= lo and b >= hi for a,b in union(added)):
            if background_report is not None:
                background_report['covered_rescue_skips'] = background_report.get('covered_rescue_skips',0)+1
            continue
        view=audio[lo:hi]
        if kind=='background':
            view=speech_band_view(view)
        view=conservative_gain(view)
        # The exact post-processing input, not the route name or approximate
        # acoustic profile, is what determines whether a VAD result is reusable.
        key=view.tobytes() if reuse_exact and view.ndim==1 and view.dtype==np.float32 and np.isfinite(view).all() else None
        check(cancel)
        if key is not None and key in exact_views:
            detections=exact_views[key]
            if background_report is not None:
                background_report['vad_rescue_exact_hits']=background_report.get('vad_rescue_exact_hits',0)+1
                background_report['vad_rescue_exact_samples']=background_report.get('vad_rescue_exact_samples',0)+len(view)
        else:
            calls+=1
            if kind in ('local_quiet','dynamic','background') and background_report is not None:
                counter=kind+'_rescue_calls'
                background_report[counter]=background_report.get(counter,0)+1
            detections=list(detect(view,max(.25,threshold-.12)))
            check(cancel)
            if (key is not None and view.tobytes()==key and
                    all(isinstance(a,(int,np.integer)) and not isinstance(a,(bool,np.bool_)) and
                        isinstance(b,(int,np.integer)) and not isinstance(b,(bool,np.bool_)) and
                        0<=a<b<=len(view) for a,b in detections)):
                exact_views[key]=tuple(detections)
        for a,b in detections:
            a=max(0,int(a)); b=min(hi-lo,int(b))
            if b>a: added.append((lo+a,lo+b))
    return union(added),calls


def recovery_view(audio):
    """Choose one bounded alternate, not a speech/music classifier.

    Quiet in-band signals retain their original spectral characteristics; other
    signals use the existing speech-band filter. No change to sample positions.
    """
    import numpy as np
    from .background_intelligence import profile, speech_band_view
    from .speech_preprocessing import conservative_gain
    x=np.asarray(audio,dtype=np.float32)
    evidence=describe(x)
    if evidence['kind'] in ('unknown','digital_silence'):
        return x, 'unusable'
    # A large DC bias can hide quiet speech from peak-based gain and
    # force unnecessary spectral filtering. Remove it only on the alternate
    # view, when sustained bias dominates genuine AC energy. Do not attempt
    # to repair clipping or classify music/noise from amplitude.
    if evidence['kind'] != 'clipped' and len(x) >= 3200:
        dc = float(np.mean(x, dtype=np.float64))
        if abs(dc) >= .015:
            centered = x - np.float32(dc)
            ac_peak = float(np.max(np.abs(centered)))
            # Require actual variation; no gain on a flat line or near-zero noise.
            if .002 <= ac_peak <= min(.20, abs(dc)*.75):
                n = len(x)//1600
                means = np.mean(x[:n*1600].reshape(n,1600), axis=1)
                if np.all(np.abs(means-dc) <= max(.003, abs(dc)*.20)):
                    spectral = profile(centered)
                    if spectral['kind'] not in ('unknown','out_of_band'):
                        return conservative_gain(centered), 'dc_corrected_gain'
    if evidence['kind'] != 'clipped':
        from .tonal_interference import reduce_tone
        reduced = reduce_tone(x)
        if reduced is not x:
            return conservative_gain(reduced), 'coherent_tone_reduction'
        from .stationary_noise import reduce_stationary_noise
        reduced = reduce_stationary_noise(x)
        if reduced is not x:
            enhanced = conservative_gain(reduced)
            if enhanced is reduced:
                # Require contrast against the residual floor, not just low amplitude.
                frames = reduced[:len(reduced)//1600*1600].reshape(-1,1600)
                centered = frames - frames.mean(axis=1, keepdims=True)
                np.square(centered, out=centered)
                floor = float(np.quantile(np.sqrt(np.mean(centered, axis=1)), .20))
                enhanced = local_quiet_gain(reduced, min_ac_rms=max(.0015, 3*floor))
                if enhanced is not reduced:
                    return enhanced, 'stationary_noise_local_gain'
            return enhanced, 'stationary_noise_reduction'
    if evidence['kind']=='quiet':
        spectral=profile(x)
        if spectral['kind'] not in ('unknown','out_of_band'):
            boosted=conservative_gain(x)
            if boosted is not x:
                return boosted, 'original_gain'
    filtered=speech_band_view(x)
    enhanced=conservative_gain(filtered)
    if enhanced is filtered and len(filtered)>=8000:
        enhanced=local_quiet_gain(filtered)
        if enhanced is not filtered:
            return enhanced, 'speech_band_local_gain'
    return enhanced, 'speech_band'


def local_quiet_gain(audio, *, min_ac_rms=.0015):
    """Boost sustained quiet runs in a private alternate, with internal fades.

    Complete 100 ms blocks, at least 300 ms of quiet variation. Never boost
    neighboring loud blocks or exact silence; cap gain at 2x. No speech label.
    """
    import numpy as np
    x=np.asarray(audio,dtype=np.float32)
    if x.ndim!=1 or len(x)<8000 or not np.isfinite(x).all(): return x
    block=1600
    n=len(x)//block
    frames=x[:n*block].reshape(n,block)
    peaks=np.max(np.abs(frames),axis=1)
    if float(np.max(np.abs(x)))<.20: return x
    # Reject DC-only and near-silent blocks, including stationary offsets.
    ac=frames-frames.mean(axis=1,keepdims=True)
    np.square(ac, out=ac)
    rms=np.sqrt(np.mean(ac,axis=1))
    quiet=(peaks>=.004)&(peaks<.08)&(rms>=min_ac_rms)
    edges=np.flatnonzero(np.diff(np.r_[False,quiet,False]))
    result=None
    for a,b in zip(edges[::2],edges[1::2]):
        if b-a<3: continue
        lo,hi=int(a)*block,int(b)*block
        gain=min(2.,.12/float(peaks[a:b].max()))
        if gain<=1.05: continue
        if result is None: result=x.copy()
        # The private result already contains the original samples. Apply
        # the constant middle and the two short fades without a full envelope
        # or a second run-sized product. Preserve float32 multiplication.
        fade=800
        result[lo:lo+fade] *= np.linspace(1,gain,fade,dtype=np.float32)
        result[lo+fade:hi-fade] *= np.float32(gain)
        result[hi-fade:hi] *= np.linspace(gain,1,fade,dtype=np.float32)
    return x if result is None else result
