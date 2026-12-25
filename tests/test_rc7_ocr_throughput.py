import threading
import numpy as np
import pytest
from vnvoice.video_ocr import verify_reader, take_batch, ExactFrameCache


def test_selective_batch_preserves_order_and_skips_high_confidence():
    values=[('a',.99),('',0),('c',.6),('d',.95)]
    class Secondary:
        def __call__(self,img): return ('recovered',.96) if img==1 else ('c',.8)
        def batch(self,images,cancel=None):
            assert images==[1,2]
            return [self(i) for i in images]
    reader=verify_reader(lambda i:values[i],Secondary())
    assert reader.batch(list(range(4)))==[reader(i) for i in range(4)]


def test_batch_cancel_and_incomplete_output():
    event=threading.Event();event.set()
    with pytest.raises(InterruptedError): verify_reader(lambda _:('',0),lambda _:('',0)).batch([1],event)
    class Missing:
        def batch(self,images,cancel=None): return []
    with pytest.raises(RuntimeError): verify_reader(lambda _:('',0),Missing()).batch([1])


def test_batch_memory_bound():
    image=np.zeros((1024,1024),dtype=np.uint8)
    stream=iter((i,image) for i in range(30))
    assert len(take_batch(stream))==16
    assert len(take_batch(stream))==14
    assert not take_batch(stream)


def test_shared_reader_initialization(monkeypatch,tmp_path):
    import vnvoice.video_ocr as m
    source=tmp_path/'clip';source.write_bytes(b'x')
    monkeypatch.setattr(m,'probe',lambda _: (2,2,1))
    calls=[]
    def factory(*args):
        calls.append(1)
        return lambda img: ('hello',.99) if img[0,0] else ('',0.)
    monkeypatch.setattr(m,'rapid_reader',factory)
    def frames(*args, native=False, **kwargs):
        if native:
            for t,v in [(0,0),(250,1),(500,1)]:yield t,np.full((2,2),v,dtype=np.uint8)
        else:
            for t,v in enumerate([0,1,1,1]):yield t,np.full((2,2),v,dtype=np.uint8)
    monkeypatch.setattr(m,'frames',frames)
    r=m.recognize_visual(source,engine='rapid',model_dir=tmp_path,refine_timing=True)
    assert len(calls)==1 and r['timing_refinement']['calls']==0
    assert r['timing_refinement']['cache_hits']>0


def test_extract_embedded_text_stream(tmp_path):
    import shutil,subprocess
    from vnvoice.embedded_subtitles import list_text_streams,extract_text_stream
    if not shutil.which('ffmpeg'):pytest.skip('FFmpeg missing')
    s=tmp_path/'sample.srt';s.write_text('1\n00:00:00,500 --> 00:00:01,500\n你好\n',encoding='utf-8')
    p=tmp_path/'sample.mkv'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x90:d=2','-i',str(s),'-c:v','mpeg4','-c:s','srt',str(p)],check=True)
    streams=list_text_streams(p);assert len(streams)==1
    cues=extract_text_stream(p,streams[0]['index']);assert [(c.start_ms,c.end_ms,c.text) for c in cues]==[(500,1500,'你好')]
    with pytest.raises(ValueError):extract_text_stream(p,0)


def test_nonfinite_preview_gain_rejected():
    from vnvoice.live_mix import preview_gains
    with pytest.raises(ValueError):preview_gains({'original':float('inf')})
    assert preview_gains({'original':1,'narration':1})=={'original':.5,'narration':.5}


def test_portable_tesseract_candidates(tmp_path):
    from vnvoice.tesseract_runtime import candidates
    paths=list(candidates(environ={'VNVOICE_PORTABLE_ROOT':str(tmp_path),'PATH':''}))
    assert tmp_path/'engines/tesseract/tesseract.exe' in paths
