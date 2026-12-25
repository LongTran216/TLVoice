import numpy as np
import soundfile as sf
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_verification import compare_transcript

@pytest.mark.parametrize('enabled,observed,blocked',[(True,'sai',True),(True,'Xin chào',False),(False,'sai',False)])
def test_export_quality(tmp_path,monkeypatch,enabled,observed,blocked):
    import vnvoice.service, vnvoice.speech_verification
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.sin(np.arange(12000)*.1)*.1,24000))
    calls=[]; events=[]
    def review(texts,paths,**kw):
        calls.append(list(texts))
        if kw.get('progress'): kw['progress'](1,1,'Kiểm chứng nội dung TTS bằng ASR')
        return dict(model='small',chunks=[dict(chunk=1,**compare_transcript(texts[0],observed))])
    monkeypatch.setattr(vnvoice.speech_verification,'review_chunks',review)
    target=tmp_path/'out.wav'; target.write_bytes(b'old output')
    args=dict(target_duration_ms=1000,quality_check=enabled,progress=lambda *e:events.append(e))
    if blocked:
        with pytest.raises(ValueError,match='chưa xuất audio'):
            render_subtitle_dubbing([Cue(0,1000,'Xin chào')],str(target),**args)
        assert target.read_bytes()==b'old output'
    else:
        render_subtitle_dubbing([Cue(0,1000,'Xin chào')],str(target),**args)
        assert sf.info(str(target)).frames==24000
        assert events[-1][0]==events[-1][1]
    assert len(calls)==int(enabled)
    assert [e[0] for e in events]==sorted(e[0] for e in events)
    assert len({e[1] for e in events})==1
