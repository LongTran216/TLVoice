import numpy as np
import soundfile as sf
import shutil
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue


def test_clause_split_exact():
    text='Xin chào, chúng ta đi thôi!'
    parts=d.recovery_fragments(text)
    assert len(parts)==2 and ''.join(parts)==text
    assert not d.recovery_fragments('Không có dấu ngắt')
    assert not d.recovery_fragments('A, B, C')


def test_recovery_review_and_render(tmp_path,monkeypatch):
    import vnvoice.service
    calls=[]
    text='Xin chào, chúng ta đi thôi!'
    def synth(t,out,voice=''):
        calls.append(t)
        sf.write(out,np.full(96000 if t==text else 24000,.2),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    def filt(src,dst,tempo,rate,cancel=None):
        if tempo==1: shutil.copyfile(src,dst)
        else: sf.write(dst,np.full(int(sf.info(src).frames/tempo),.2),rate)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    args=([Cue(0,2500,text)],str(tmp_path/'out.wav'))
    kw=dict(target_duration_ms=2500,alignment_mode='safe')
    result=d.render_subtitle_dubbing(*args,**kw,review_only=True,verify_fit=True)
    assert result['rows'][0]['clause_recovery']=='shorter'
    assert result['rows'][0]['status']=='recovered'
    assert ''.join(calls[1:])==text
    assert sf.info(d.render_subtitle_dubbing(*args,**kw)).frames==60000


def test_recovery_keeps_original_if_worse(tmp_path,monkeypatch):
    import vnvoice.service
    source=tmp_path/'original.wav'; sf.write(source,np.full(24000,.2),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(48000,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:shutil.copyfile(src,dst))
    result,status=d.retry_fragmented_speech('Xin chào, chúng ta đi thôi!','',source,tmp_path,0,1,24000)
    assert result==source and status=='not_shorter'


def test_cached_clause_review_export(tmp_path,monkeypatch):
    import vnvoice.service
    calls=[]
    text='Xin chào, chúng ta đi thôi!'
    def synth(t,out,voice=''):
        calls.append(t); sf.write(out,np.full(96000 if t==text else 24000,.2),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:shutil.copyfile(src,dst))
    args=([Cue(0,2500,text)],str(tmp_path/'out.wav'))
    kw=dict(target_duration_ms=2500,alignment_mode='safe',checkpoint_dir=tmp_path/'cache')
    assert d.render_subtitle_dubbing(*args,**kw,review_only=True,verify_fit=True)['rows'][0]['clause_recovery']=='shorter'
    assert len(calls)==3
    assert d.render_subtitle_dubbing(*args,**kw,review_only=True,verify_fit=True)['rows'][0]['clause_recovery']=='cached'
    d.render_subtitle_dubbing(*args,**kw)
    assert len(calls)==3


def test_no_numeric_split():
    assert not d.recovery_fragments('Giá là 123,456 đồng, xin cảm ơn!')
