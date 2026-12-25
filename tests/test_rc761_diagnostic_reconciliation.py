from types import SimpleNamespace as NS
from vnvoice.speaker_report import snapshot, build_report, encode_session_evidence, decode_session_evidence, merge_retry_evidence
from vnvoice.media_integrity import source_signature


def cue(i, text='hello', speaker='Chưa rõ'):
    return NS(start_ms=i*1000,end_ms=i*1000+500,text=text,speaker=speaker)


def test_edit_preserves_only_local():
    old=[cue(i) for i in range(4)]
    evidence=snapshot(old,range(4),['missing_vad','unusable_voice_sample','identity_rival','missing_vad'])
    new=[cue(0),cue(1),cue(2),cue(3,'changed')]
    assert [r['reason'] for r in build_report(new,evidence=evidence)['rows']]==['missing_vad','unusable_voice_sample',None,None]


def test_insert_delete_reorder_and_duplicate():
    a,b,c=cue(0),cue(1),cue(2)
    old=snapshot([a,b,c],[0,1,2],['missing_vad']*3)
    new=[c,cue(4),a,a]
    assert [r['reason'] for r in build_report(new,evidence=old)['rows']]==['missing_vad',None,None,None]


def test_label_change_and_session_roundtrip(tmp_path):
    source=tmp_path/'video.mp4'; source.write_bytes(b'video')
    old=[cue(0),cue(1),cue(2)]
    saved=(str(source.resolve()),source_signature(source),snapshot(old,[0,1,2],['missing_vad','missing_vad','identity_rival']))
    data=encode_session_evidence(source,old,saved)
    new=[cue(1),cue(0,speaker='Nam'),cue(2)]
    restored=decode_session_evidence(source,new,data)
    assert restored[2][2]=={0:'missing_vad'}
    assert decode_session_evidence(source,new,encode_session_evidence(source,new,saved))==restored
    source.write_bytes(b'changed'); assert decode_session_evidence(source,new,data) is None


def test_retry_after_edit():
    old=[cue(0),cue(1),cue(2)]
    before=[cue(0),cue(1,'edited'),cue(2)]
    after=[cue(0),cue(1,'edited','Nam'),cue(2)]
    evidence=snapshot(old,[0,1,2],['missing_vad','missing_vad','identity_rival'])
    assert merge_retry_evidence(before,after,[1],['direct'],[],evidence)[2]=={0:'missing_vad',1:'direct'}


def test_many_cues():
    old=[cue(i) for i in range(454)]
    evidence=snapshot(old,range(198),['missing_vad']*198)
    new=list(old); new[0]=cue(0,'edited')
    assert build_report(new,evidence=evidence)['unknown_reasons']=={'not_measured':257,'missing_vad':197}


def test_old_duplicate_and_changed_timing():
    a,b,c=cue(0),cue(1),cue(2)
    evidence=snapshot([a,a,b,c],range(4),['missing_vad']*4)
    changed=cue(1); changed.end_ms+=1
    assert [r['reason'] for r in build_report([a,changed,c],evidence=evidence)['rows']]==[None,None,'missing_vad']
