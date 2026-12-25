from pathlib import Path
from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.chinese_asr import resolve_gap_verifier


def test_missing_or_wrong_language_verifier():
    def missing(name): return {'ready':False,'path':'missing/model'}
    assert resolve_gap_verifier('none','zh',inspect=missing)==('none',None,'')
    name,info,note=resolve_gap_verifier('paraformer-zh','zh',inspect=missing)
    assert name=='none' and info is None and 'Thiếu model' in note
    name,info,note=resolve_gap_verifier('paraformer-zh','vi',inspect=lambda _:pytest.fail('must not inspect'))
    assert name=='none' and info is None and 'không hỗ trợ' in note
    ready={'ready':True,'path':'local'}
    assert resolve_gap_verifier('sensevoice','zh',inspect=lambda _:ready)==('sensevoice',ready,'')
    with pytest.raises(ValueError): resolve_gap_verifier('bad','zh')


def test_missing_verifier_does_not_abort_whisper(tmp_path,monkeypatch,caplog):
    import sys
    from vnvoice import subtitle_ai,model_manager,asr_runtime,adaptive_asr,asr_recovery,chinese_asr
    p=tmp_path/'source.mp4';p.write_bytes(b'x')
    model=tmp_path/'whisper';model.mkdir();(model/'model.bin').write_bytes(b'x')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model)})
    monkeypatch.setattr(chinese_asr,'inspect_asr',lambda *a:{'ready':False,'path':'missing'})
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(128000))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    def seg(a,b,text): return S(start=a,end=b,text=text,avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[])
    class Model:
        def __init__(self,*a,**kw):pass
        def transcribe(self,*a,**kw):return iter([seg(.1,1.,'八戒')]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda m,w,r,*a,**k:r)
    monkeypatch.setattr(asr_recovery,'recover_gaps',lambda m,w,r,*a,**kw:r+[seg(2.,3.,'悟空')])
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda *a:pytest.fail('missing model must not load'))
    messages=[]
    cues=subtitle_ai.transcribe_video(str(p),language='auto',recognition_mode='adaptive',alignment_mode='fast',gap_verifier='paraformer-zh',progress=lambda a,b,c:messages.append(c),checkpoint_dir=tmp_path/'cache')
    assert len(cues)==2 and any('dùng hai cấu hình Whisper' in m for m in messages)
    assert 'Thiếu model' in caplog.text


def test_workspace_hooks():
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    part=code.split('    def _video_ai_tab(self):',1)[1].split('    def _video_fullscreen(self):',1)[0]
    for key in ('asr','speaker','translation'):
        assert f'section("{key}",' in part
    assert 'recognitionSection' in part and '_recognition_style(' in part
    assert 'StudioCheckBox(' in part and 'recognition_active_section' in part
    assert 'setEnabled(available)' in part
