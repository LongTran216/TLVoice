import wave
import shutil
import subprocess
import pytest
from test_rc121_coverage import pcm, Model
from vnvoice.coverage_asr import audit_coverage
from vnvoice.stereo_recovery import prepare_stereo

@pytest.fixture
def stereo(tmp_path):
    p=tmp_path/'stereo.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((2,2,16000,0,'NONE','')); f.writeframes(b'\x00\x01\x00\xff'*48000)
    return p

def test_stereo_confirmation(pcm,stereo):
    m=Model(['','','','好','好'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,stereo=stereo)
    assert [s.text for s in out]==['好'] and r['stereo_recovered']==1 and r['stereo_passes']==2

def test_stereo_candidate_preserved(pcm,stereo):
    pending=[]
    out,r=audit_coverage(Model(['','','','好','']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,stereo=stereo,pending=pending)
    assert not out and r['unresolved'][0]['stereo']==['好',''] and pending[0][2][0][0].text=='好'

def test_no_stereo_if_agreement(pcm,stereo):
    m=Model(['好','好']); out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},stereo=stereo)
    assert m.calls==2 and r['stereo_passes']==0

def test_checkpoint_resume(pcm,stereo,tmp_path):
    args=(pcm,pcm,[],'zh',3,{'beam_size':6})
    kw=dict(bandpass=pcm,stereo=stereo,checkpoint=tmp_path/'cache')
    out,r=audit_coverage(Model(['','','','好','好']),*args,**kw)
    m=Model([]); out2,r2=audit_coverage(m,*args,**kw)
    assert m.calls==0 and r2['cache_hits']==5 and out2[0].text==out[0].text

def test_stereo_extract(pcm,stereo,tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg unavailable')
    target=tmp_path/'out.wav'; assert prepare_stereo(stereo,pcm,target)==target
    with wave.open(str(target),'rb') as f: assert f.getnchannels()==2 and f.getnframes()==48000 and f.readframes(1)==b'\x00\x01\x00\xff'
    assert prepare_stereo(pcm,pcm,tmp_path/'mono.wav') is None
