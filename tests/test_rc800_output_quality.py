from pathlib import Path
import pytest
from vnvoice import long_video_composer as c
from test_rc799_seamless_audio import ff

@pytest.fixture
def metadata(tmp_path,monkeypatch):
    p=tmp_path/'out.mp4';p.write_bytes(b'x')
    v=dict(codec_type='video',codec_name='h264',width=640,height=360,duration='2.0')
    a=dict(codec_type='audio',codec_name='aac',channels=1,sample_rate='48000',duration='2.0')
    monkeypatch.setattr(c,'_probe',lambda *args:{'streams':[v,a],'format':{'duration':'2.0'}})
    return p,v,a

@pytest.mark.parametrize('field,value',[('duration',None),('sample_rate','44100'),('channels',2),('codec_name','mp3'),('duration','1.7')])
def test_reject_invalid_audio(metadata,tmp_path,field,value):
    p,v,a=metadata;a[field]=value
    with pytest.raises(RuntimeError): c._inspect_output(p,c.ComposeOptions(width=640,height=360),2,tmp_path,None)

def test_real_output(tmp_path):
    v=tmp_path/'v.mp4';a=tmp_path/'a.wav'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    ff('-f','lavfi','-i','sine=frequency=400:sample_rate=48000:duration=2',a)
    r=c.compose_long_video([v],a,tmp_path/'out.mp4',c.ComposeOptions(width=640,height=360,fps=15,normalize_chapters=True))
    q=r['output_quality'];assert q['status']=='metadata_pass' and q['av_delta_seconds']<.12
    assert q['loudness']['lufs'] is not None
    print(q)
