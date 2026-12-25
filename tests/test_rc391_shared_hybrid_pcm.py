import threading
import wave
import shutil
import pytest
from vnvoice import subtitle_recovery, chinese_asr, decoded_audio_cache, emotional_dubbing, model_manager, ctc_alignment, recovery_alignment

@pytest.fixture
def workflow(tmp_path, monkeypatch):
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
    folder=tmp_path/'models'/'alignment'/'zh'; folder.mkdir(parents=True)
    for name in ('alignment.json','model.onnx'): (folder/name).touch()
    monkeypatch.setattr(model_manager,'app_root',lambda:tmp_path)
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda name,lang:(name,{'path':str(tmp_path)},None))
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda name,*a:name)
    monkeypatch.setattr(ctc_alignment,'LocalCTC',lambda folder:None)
    calls=[]
    def prepare(src,dst,**kw):
        calls.append(('prepare',dst)); shutil.copyfile(src,dst); return {'recovered':False}
    def analyse(wav,cues,recognizer,indices,**kw):
        assert wav.is_file(); calls.append((recognizer,wav))
        return [dict(row=i+1,event='speech',reference_text=cues[i].text) for i in indices]
    def align(checked,wav,*a,**kw):
        assert wav.is_file(); calls.append(('ctc',wav)); return checked
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    monkeypatch.setattr(emotional_dubbing,'analyse',analyse)
    monkeypatch.setattr(recovery_alignment,'align_candidates',align)
    report=dict(visual_original=[dict(start_ms=0,end_ms=1000,text='今天价格很贵',confidence=.99,count=5,review=False)],result=[])
    return source,report,calls,folder

@pytest.mark.parametrize('cached',[False,True])
def test_one_pcm_for_all_stages(workflow,tmp_path,cached):
    source,report,calls,_=workflow
    result=subtitle_recovery.verify(source,report,checkpoint_dir=tmp_path/'cache' if cached else None)
    assert len(result['recovery_candidates'])==1
    assert [x[0] for x in calls]==['prepare','sensevoice','paraformer-zh','ctc']
    assert len({x[1] for x in calls})==1 and not calls[0][1].exists()

def test_without_ctc(workflow):
    source,report,calls,folder=workflow; (folder/'model.onnx').unlink()
    assert subtitle_recovery.verify(source,report)['recovery_candidates']
    assert [x[0] for x in calls]==['prepare','sensevoice','paraformer-zh']
    assert not calls[0][1].exists()

@pytest.mark.parametrize('event',['mutation','cancel','error'])
def test_ctc_cleanup_and_integrity(workflow,monkeypatch,event):
    source,report,calls,_=workflow; cancel=threading.Event()
    def align(checked,wav,*a,**kw):
        if event=='mutation': source.write_bytes(b'changed')
        elif event=='cancel': cancel.set()
        else: raise ValueError('test CTC error')
        return checked
    monkeypatch.setattr(recovery_alignment,'align_candidates',align)
    if event=='error':
        result=subtitle_recovery.verify(source,report,cancel=cancel)
        assert result['recovery_warnings'] and result['recovery_candidates']
    else:
        with pytest.raises(RuntimeError if event=='mutation' else InterruptedError):
            subtitle_recovery.verify(source,report,cancel=cancel)
    assert not calls[0][1].exists()

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg absent')
def test_real_decode_once(workflow,monkeypatch):
    from vnvoice.asr_runtime import extract_audio
    source,report,calls,_=workflow
    def prepare(src,dst,**kw):
        calls.append(('prepare',dst)); return extract_audio(src,dst,cancel=kw.get('cancel'))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    assert subtitle_recovery.verify(source,report)['recovery_candidates']
    assert sum(x[0]=='prepare' for x in calls)==1
    assert not calls[0][1].exists()
