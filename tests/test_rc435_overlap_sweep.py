import random
from vnvoice.subtitle_dubbing import flag_unaligned_overlaps
from vnvoice.video_tools import Cue


def test_sweep_matches_pairwise():
    rng=random.Random(435)
    for _ in range(50):
        spans=[(rng.randrange(30),rng.randrange(1,40)) for _ in range(80)]
        cues=[Cue(a,a+1,'x') for a,d in spans]
        rows=[dict(audio_ms=d,status='fit') for a,d in spans]
        flag_unaligned_overlaps(cues,rows)
        for i,(a,d) in enumerate(spans):
            overlaps=[max(0,min(a+d,b+e)-max(a,b)) for j,(b,e) in enumerate(spans) if j!=i]
            assert rows[i].get('overlap_count',0)==sum(x>0 for x in overlaps)
            assert rows[i].get('overlap_ms',0)==max(overlaps)


def test_dense_overlaps():
    cues=[Cue(0,100,'x') for _ in range(10000)]
    rows=[dict(audio_ms=100,status='fit') for _ in cues]
    flag_unaligned_overlaps(cues,rows)
    assert all(r['overlap_count']==9999 and r['overlap_ms']==100 for r in rows)


def test_measured_span_overrides_rounded_duration():
    cues=[Cue(0,100,'x'),Cue(100,200,'y')]
    rows=[dict(audio_ms=101,timing_authority={'sample_span':{'start_frame':0,'end_frame':2400,'sample_rate':24000}}),dict(audio_ms=100)]
    flag_unaligned_overlaps(cues,rows)
    assert not any('overlap_ms' in r for r in rows)


def test_export_reports_actual_overlap(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import service
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    def fake(text,output,voice=''):
        sf.write(output,np.full(24000,.1,dtype='float32'),24000)
        return output
    monkeypatch.setattr(service,'synthesize',fake)
    cues=[Cue(0,500,'one'),Cue(500,900,'two')]
    report={}
    output=tmp_path/'out.wav'
    render_subtitle_dubbing(cues,str(output),target_duration_ms=2000,alignment_mode='off',timing_out=report)
    assert sf.info(output).frames==48000
    assert all(r['overlap_count']==1 and 498<=r['overlap_ms']<=500 for r in report['rows'])
    assert all(r['status']=='review' and r['actual_speed']==1.0 for r in report['rows'])
