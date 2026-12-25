"""Bounded-memory signal checks; not a musical or vocal quality rating."""
import math


def inspect_audio(path, cancel=None, *, expected_frames=None):
    import numpy as np
    import soundfile as sf
    peak=energy=0.0
    samples=clipped=quiet=frames=0
    with sf.SoundFile(str(path)) as src:
        rate, channels, declared=src.samplerate,src.channels,len(src)
        if rate!=48000 or channels!=2 or declared<=0:
            raise ValueError('WAV phải là stereo 48 kHz và không rỗng')
        if expected_frames is not None and declared!=expected_frames:
            raise ValueError('Sai số mẫu WAV')
        while True:
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm định nhạc')
            a=src.read(65536,dtype='float32',always_2d=True)
            if not len(a): break
            if not np.isfinite(a).all(): raise ValueError('WAV chứa mẫu không hữu hạn')
            frames+=len(a); samples+=a.size
            magnitude=np.abs(a)
            peak=max(peak,float(np.max(magnitude)))
            energy+=float(np.sum(np.square(a,dtype=np.float64)))
            clipped+=int(np.count_nonzero(magnitude>=32767/32768))
            quiet+=int(np.count_nonzero(np.max(magnitude,axis=1)<0.001))
    if frames!=declared or peak==0: raise ValueError('WAV bị cắt cụt hoặc hoàn toàn im lặng')
    db=lambda x: round(20*math.log10(max(x,1e-12)),2)
    rms=db(math.sqrt(energy/samples)); warnings=[]
    if clipped: warnings.append('Có mẫu sát ngưỡng clipping')
    if rms<-45: warnings.append('Tín hiệu rất nhỏ')
    if quiet/frames>.5: warnings.append('Hơn 50% mẫu thời gian có mức dưới -60 dBFS')
    return dict(peak_dbfs=db(peak),rms_dbfs=rms,clipped_samples=clipped,quiet_frame_ratio=round(quiet/frames,4),frames=frames,warnings=warnings)
