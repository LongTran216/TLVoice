import numpy as np
import pytest
import soundfile as sf
from vnvoice import subtitle_dubbing as d, service
from vnvoice.video_tools import Cue

RATE = 24000

@pytest.mark.parametrize('mode', ['safe','custom','off','strict','adaptive','natural_no_overlap'])
def test_audio_only_exact_pcm(tmp_path, monkeypatch, mode):
    clips = [np.full(301+i%3, 1000+i, dtype=np.int16) for i in range(24)]
    monkeypatch.setattr(service,'synthesize',lambda text,path,**kw: sf.write(path,clips[int(text)],RATE))
    report={}; target=tmp_path/'out.wav'
    d.render_subtitle_dubbing([Cue(i,i+1,str(i)) for i in range(24)],str(target),alignment_mode=mode,timing_out=report)
    expected=np.concatenate([*clips,np.zeros(6000,dtype=np.int16)])
    assert report['output_frames']==len(expected) and report['sample_rate']==RATE
    np.testing.assert_array_equal(sf.read(target,dtype='int16')[0],expected)
    cursor=0
    for row,clip in zip(report['rows'],clips):
        assert row['timing_authority']['sample_span']==dict(start_frame=cursor,end_frame=cursor+len(clip),sample_rate=RATE)
        assert row['actual_speed']==1
        cursor+=len(clip)


def test_audio_only_keeps_real_gaps(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'synthesize',lambda text,path,**kw: sf.write(path,np.full(301,1000,dtype=np.int16),RATE))
    p=tmp_path/'out.wav'; report={}
    d.render_subtitle_dubbing([Cue(10,11,'a'),Cue(40,41,'b')],str(p),timing_out=report)
    data=sf.read(p,dtype='int16')[0]
    assert len(data)==960+301+6000
    assert not np.any(data[:240]) and not np.any(data[541:960]) and not np.any(data[1261:])
    assert np.all(data[240:541]==1000) and np.all(data[960:1261]==1000)


def test_cues_snapshot_before_callbacks(tmp_path,monkeypatch):
    cues=[Cue(0,1,'a'),Cue(1,2,'b')]; seen=[]
    def synth(text,path,**kw):
        seen.append(text); sf.write(path,np.full(301,1000,dtype=np.int16),RATE)
    def progress(i,n,msg):
        if i==0: cues[1].text='changed'; cues[1].start_ms=100000
    monkeypatch.setattr(service,'synthesize',synth)
    p=tmp_path/'out.wav'
    d.render_subtitle_dubbing(cues,str(p),progress=progress)
    assert seen==['a','b'] and sf.info(p).frames==6602


@pytest.mark.parametrize('phase',['quality','mix','review','review_quality'])
def test_clip_changed_after_planning_rejects(tmp_path,monkeypatch,phase):
    monkeypatch.setattr(service,'synthesize',lambda text,path,**kw: sf.write(path,np.full(300,1000,dtype=np.int16),RATE))
    paths=[]
    def review(cues,files,*args,**kw):
        paths.extend(files)
        return files,dict(model='fake',chunks=[dict(review=False) for _ in files])
    monkeypatch.setattr('vnvoice.dubbing_quality.review_dubbing',review)
    # Capture normalized output without relying on the engine's raw file.
    orig=d.normalize_owned_voice
    def normalize(raw,target,*args,**kw):
        result=orig(raw,target,*args,**kw); paths.append(target); return result
    monkeypatch.setattr(d,'normalize_owned_voice',normalize)
    def progress(i,n,msg):
        if ((phase in ('quality','review_quality') and msg=='Đã đối chứng nội dung TTS') or
            (phase=='mix' and msg.startswith('Căn chỉnh')) or
            (phase=='review' and msg=='Đã kiểm tra thời lượng TTS')):
            sf.write(paths[0],np.full(300,2000,dtype=np.int16),RATE)
    p=tmp_path/'out.wav'; p.write_bytes(b'previous')
    with pytest.raises(RuntimeError,match='Audio câu đã thay đổi'):
        d.render_subtitle_dubbing([Cue(0,500,'a')],str(p),target_duration_ms=1000,alignment_mode='natural_no_overlap',quality_check=phase in ('quality','review_quality'),review_only=phase in ('review','review_quality'),verify_fit=phase in ('review','review_quality'),progress=progress)
    assert p.read_bytes()==b'previous'
