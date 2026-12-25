from vnvoice.subtitle_dubbing import flag_unaligned_overlaps, render_subtitle_dubbing
from vnvoice.video_tools import Cue
import numpy as np
import soundfile as sf


def test_nested_overlap_counts():
    cues=[Cue(0,1000,'a'), Cue(100,900,'b'), Cue(200,800,'c'), Cue(1000,1200,'d')]
    rows=[dict(audio_ms=n,status='fit') for n in (1000,800,600,200)]
    flag_unaligned_overlaps(cues, rows)
    assert [r.get('overlap_count',0) for r in rows]==[2,2,2,0]
    assert [r.get('overlap_ms',0) for r in rows]==[800,800,600,0]


def test_off_review_does_not_speed_up(tmp_path,monkeypatch):
    import vnvoice.service
    def fake(text, output, voice=''):
        sf.write(output,np.full(24000,.1,dtype='float32'),24000)
        return output
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    report=render_subtitle_dubbing([Cue(0,500,'one'),Cue(500,900,'two')],str(tmp_path/'out.wav'),target_duration_ms=1300,alignment_mode='off',review_only=True,verify_fit=True)
    assert [r['actual_speed'] for r in report['rows']]==[1.,1.]
    assert 198 <= report['rows'][1]['overflow_ms'] <= 200
    assert 498 <= report['rows'][0]['overlap_ms'] <= 500


def test_off_render_rejects_overflow_without_overwrite(tmp_path,monkeypatch):
    import pytest
    import vnvoice.service
    def fake(text,output,voice=''):
        sf.write(output,np.full(24000,.1,dtype='float32'),24000)
        return output
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    output=tmp_path/'out.wav'; output.write_bytes(b'previous')
    with pytest.raises(ValueError,match='vượt cuối video'):
        render_subtitle_dubbing([Cue(500,900,'one')],str(output),target_duration_ms=1000,alignment_mode='off')
    assert output.read_bytes()==b'previous'


def test_overlap_cancel():
    import pytest
    from threading import Event
    event=Event(); event.set()
    with pytest.raises(InterruptedError):
        flag_unaligned_overlaps([Cue(0,1000,'a')],[dict(audio_ms=1000,status='fit')],event)
