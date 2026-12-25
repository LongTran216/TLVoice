import shutil
import subprocess
import numpy as np
import pytest
from vnvoice.speech_timing import cue_evidence, retry_rows, normalize_spans, evidence_text
from vnvoice.voice_classifier import analyze_cues, UNKNOWN


def test_timing_dedup_and_gaps():
    e=cue_evidence([(8000,16000),(12000,20000),(36000,40000)],48000,1000)
    assert (e.start_ms,e.end_ms,e.speech_ms,e.span_count)==(1500,3500,1000,2)
    assert set(e.flags)=={'leading_gap','trailing_gap','multiple_regions'}
    assert 'không xác nhận' in evidence_text(e)


def test_no_speech_and_clip():
    assert cue_evidence([],16000,0).flags==('no_speech',)
    assert normalize_spans([(-20,100),(90,200),(500,1000)],600)==[(0,200),(500,600)]
    assert 'short_speech' in cue_evidence([(0,100)],16000,0).flags


def test_retry_preserves_known_rows():
    assert retry_rows(['Nam (ước lượng)','Nữ (ước lượng)','','Chưa xác định','Chưa rõ · Nữ'])==[2,3,4]


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg missing')
def test_real_decode_fake_vad_timing(tmp_path):
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=3',str(p)],check=True)
    calls=[]
    def gate(x):
        calls.append(len(x)); return [(8000,24000)]
    results=analyze_cues(p,[(0,2000),(3000,4000)],classifier=lambda x: np.array([.95,.05]),gate=gate)
    assert results[0][0]=='Nam (ước lượng)'
    assert results[1]==(UNKNOWN,0.)
    assert results.timing[0].start_ms==500
    assert results.timing[0].end_ms==1500
    assert results.timing[1].flags==('outside_audio',)


def test_exact_cue_locks_and_unlock():
    from vnvoice.speech_timing import edit_locks, locked_rows
    keys=['a','b','dup','dup','empty']; labels=['Nam','Nữ','Nam','Nam','']
    locks=edit_locks(keys,labels,{},range(5),True)
    assert locks=={'a':'Nam','b':'Nữ'}
    assert locked_rows(keys,labels,locks)=={0,1}
    assert locked_rows(['b','a'],['Nữ','Nam mới'],locks)=={0}
    assert edit_locks(keys,labels,locks,[0],False)=={'b':'Nữ'}


def test_lock_storage_preserved_and_source_change(tmp_path):
    from vnvoice.speaker_casting import save_casting,load_casting
    p=tmp_path/'clip.mp4';p.write_bytes(b'a')
    save_casting(p,tmp_path,[],{},locks={'a':'Nam'})
    save_casting(p,tmp_path,[],{})
    assert load_casting(p,tmp_path)['locked_labels']=={'a':'Nam'}
    p.write_bytes(b'changed')
    assert load_casting(p,tmp_path) is None
    save_casting(p,tmp_path,[],{})
    assert load_casting(p,tmp_path)['locked_labels']=={}


def test_continuous_windows_never_join_separate_regions():
    from vnvoice.voice_classifier import continuous_speech_windows
    x=np.arange(48000,dtype=np.float32)
    parts=list(continuous_speech_windows(x,[(0,8000),(16000,32000),(40000,41000)]))
    assert len(parts)==2
    np.testing.assert_array_equal(parts[0],x[:8000])
    np.testing.assert_array_equal(parts[1],x[16000:32000])


def test_continuous_windows_bounded():
    from vnvoice.voice_classifier import continuous_speech_windows
    x=np.zeros(30*16000,dtype=np.float32)
    assert len(list(continuous_speech_windows(x,[(0,len(x))])))==12
