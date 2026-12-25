from types import SimpleNamespace as NS
from pathlib import Path
from vnvoice.speaker_report import snapshot, encode_session_evidence, decode_session_evidence, build_report
from vnvoice.media_integrity import source_signature
from vnvoice.video_session_recovery import save_snapshot, load_snapshot


def setup(tmp_path):
    source=tmp_path/'video.mp4'; source.write_bytes(b'video')
    cues=[NS(start_ms=0,end_ms=500,text='hello',speaker='Chưa rõ')]
    saved=(str(source.resolve()),source_signature(source),snapshot(cues,[0],['missing_vad']))
    return source,cues,saved


def test_roundtrip(tmp_path):
    source,cues,saved=setup(tmp_path)
    data=encode_session_evidence(source,cues,saved)
    p=tmp_path/'session.json'
    save_snapshot(p,dict(schema=1,video=str(source),speaker_diagnostics=data))
    recovered,_=load_snapshot(p)
    result=decode_session_evidence(source,cues,recovered['speaker_diagnostics'])
    assert result==saved
    assert build_report(cues,evidence=result[2])['unknown_reasons']=={'missing_vad':1}


def test_changed_source(tmp_path):
    source,cues,saved=setup(tmp_path)
    data=encode_session_evidence(source,cues,saved)
    source.write_bytes(b'changed video')
    assert decode_session_evidence(source,cues,data) is None
    assert encode_session_evidence(source,cues,saved) is None


def test_changed_cue(tmp_path):
    source,cues,saved=setup(tmp_path)
    data=encode_session_evidence(source,cues,saved)
    for field,value in [('text','other'),('end_ms',600),('speaker','Nam')]:
        old=getattr(cues[0],field); setattr(cues[0],field,value)
        assert decode_session_evidence(source,cues,data) is None
        assert encode_session_evidence(source,cues,saved) is None
        setattr(cues[0],field,old)


def test_invalid_optional_data(tmp_path):
    source,cues,saved=setup(tmp_path)
    data=encode_session_evidence(source,cues,saved)
    for bad in [None,{},dict(data,reasons=[[True,'x']]),dict(data,reasons=[[1,'x']]),dict(data,reasons=[[0,{}]]),dict(data,reasons=[[0,'x'],[0,'y']])]:
        assert decode_session_evidence(source,cues,bad) is None
    source.unlink()
    assert decode_session_evidence(source,cues,data) is None


def test_wiring():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert "payload['speaker_diagnostics'] = encoded" in s
    assert "data.get('speaker_diagnostics')" in s
    done=s.split('    def _video_direct_gender_done(',1)[1].split('    def ',1)[0]
    assert done.index('merge_retry_evidence(cues') < done.index('self._video_autosave_session()')


def test_backup_and_legacy_session(tmp_path):
    source,cues,saved=setup(tmp_path)
    p=tmp_path/'session.json'
    base=dict(schema=1,video=str(source))
    save_snapshot(p,dict(base,speaker_diagnostics=encode_session_evidence(source,cues,saved)))
    save_snapshot(p,dict(base,position_ms=5))
    current,_=load_snapshot(p)
    assert decode_session_evidence(source,cues,current.get('speaker_diagnostics')) is None
    p.write_text('{')
    backup,used=load_snapshot(p)
    assert used and decode_session_evidence(source,cues,backup['speaker_diagnostics'])==saved
