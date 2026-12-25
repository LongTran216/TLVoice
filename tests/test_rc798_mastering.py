import math, shutil, struct, subprocess
import pytest
from vnvoice import long_video_composer as c

@pytest.mark.parametrize('kw',[{'normalize_chapters':1},{'loudness_target':-15},{'duck_ratio':13}])
def test_validation(kw):
    with pytest.raises(ValueError): c.ComposeOptions(**kw).validate()

def test_ratio():
    _,args=c._mix_args(c.ComposeOptions(duck_ratio=2),'music.wav',4)
    assert 'ratio=2:' in args[1]

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_mastering_real(tmp_path):
    def ff(*args):
        return subprocess.run(['ffmpeg','-v','error','-y',*map(str,args)],check=True,timeout=30,stdout=subprocess.PIPE).stdout
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; z=tmp_path/'silent.wav'
    ff('-f','lavfi','-i','color=blue:size=320x180:rate=15','-t','1','-c:v','libx264',v)
    for path,amp in [(a,.05),(b,.2),(z,0)]:
        ff('-f','lavfi','-i',f'aevalsrc={amp}*sin(2*PI*400*t):s=48000:d=1.5',path)
    o=c.ComposeOptions(width=640,height=360,fps=15,normalize_chapters=True)
    r=c.compose_long_video([v],[a,b,z],tmp_path/'out.mp4',o)
    assert len(r['mastering'])==3 and r['mastering'][2]['gain_db']==0
    data=ff('-i',r['path'],'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','pipe:1')
    samples=struct.unpack('<%df'%(len(data)//4),data)
    def rms(t):
        x=samples[int(t*48000):int((t+.5)*48000)]; return math.sqrt(sum(s*s for s in x)/len(x))
    gap=20*math.log10(rms(1.8)/rms(.3)); print('output RMS gap dB',gap,'mastering',r['mastering'])
    assert abs(gap)<2 and rms(3.3)<.001
    assert r['duration']==pytest.approx(4.5,abs=.05)
