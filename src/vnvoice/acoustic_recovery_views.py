"""Conservative, bounded PCM routing for ASR recovery, not a speech classifier."""
import math
import numpy as np
from .background_intelligence import profile, speech_band_view
from .speech_preprocessing import conservative_gain
from .recovery_strategy import materially_distinct_view

RATE=16000
POLICY='rc1080-acoustic-routing-v1'

def contains_signal(audio,start,end):
    """Any nonzero PCM in sample cells touched by a relative time interval.

    Invalid or clipped bounds cannot establish evidence; no RMS threshold.
    """
    if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in (start,end)):
        return False
    if not 0<=start<end<=len(audio)/RATE+1e-9:return False
    a=max(0,math.floor(start*RATE+1e-8)); b=min(len(audio),math.ceil(end*RATE-1e-8))
    return a<b and bool(np.any(audio[a:b]))

class AcousticViews:
    """Plan two decoding views without attenuating all usable samples.

    A different beam on the same PCM is a second decoding setting, not
    independent acoustic evidence. Keep the existing lexical/timing gates.
    """
    def __init__(self,audio,telemetry):
        self.audio=audio;self.stats=telemetry;self.evidence=profile(audio)
        self._band=None;self._band_ready=False
        self.stats['regions']+=1
        kind=self.evidence['kind'];counts=self.stats['spectral_classes']
        counts[kind]=counts.get(kind,0)+1
    def band(self):
        if self._band_ready:return self._band
        self._band_ready=True
        # For clearly in-band signals a band filter does not add useful diversity.
        if self.evidence['outside_band_ratio']<.10:
            self.stats['filter_not_indicated']+=1
            return None
        x=self.audio;y=speech_band_view(x);self.stats['filter_computations']+=1
        # Do not route to a view which eliminates most input energy, even if
        # it differs spectrally. No conclusion about speech/music identity.
        nx=float(np.linalg.norm(x));ny=float(np.linalg.norm(y))
        if not np.isfinite(ny) or nx<=0 or ny<nx*.20 or not materially_distinct_view(x,y):
            self.stats['filter_rejected']+=1
            return None
        self._band=y
        return y
    def first(self):
        band=self.band() if self.evidence['kind']=='out_of_band' else None
        x=conservative_gain(band if band is not None else self.audio)
        view='band-gain' if band is not None else 'gain'
        self.stats['first_band' if band is not None else 'first_raw']+=1
        if not np.array_equal(x,band if band is not None else self.audio):self.stats['gain_applied']+=1
        return x,view
    def confirm(self,first):
        # The raw view complements a filtered or gain-adjusted first view.
        if not np.array_equal(first,self.audio):
            self.stats['confirm_raw']+=1
            return self.audio,'raw'
        band=self.band()
        if band is not None:
            self.stats['confirm_band']+=1
            return band,'band'
        self.stats['confirm_raw']+=1
        self.stats['same_pcm_distinct_beam']+=1
        return self.audio,'raw'

def counters():
    return dict(policy=POLICY,regions=0,spectral_classes={},filter_not_indicated=0,
                filter_computations=0,filter_rejected=0,first_band=0,first_raw=0,
                gain_applied=0,confirm_raw=0,confirm_band=0,same_pcm_distinct_beam=0,
                stale_weak_checkpoint_rejected=0,weak_checkpoint_not_saved=0,
                silent_rows_rejected=0,silent_row_regions=[])


def row_pcm_conflicts(audio, row, origin=0.):
    """Return exact unsupported native token intervals, or unsupported row.

    These are source-inspection hints, never evidence that speech is absent.
    Invalid word structures cannot be downgraded to segment-only evidence.
    """
    from .asr_word_evidence import valid_word_evidence, finite_number
    a,b=getattr(row,'start',None),getattr(row,'end',None)
    if not (finite_number(a) and finite_number(b) and a<b):
        return [(a,b)]
    if not valid_word_evidence(row):
        return [(a,b)]
    words=getattr(row,'words',None) or ()
    if any(not a<=w.start<w.end<=b for w in words):
        return [(a,b)]
    intervals=[(w.start,w.end) for w in words] if words else [(a,b)]
    return [(x,y) for x,y in intervals if not contains_signal(audio,x-origin,y-origin)]
