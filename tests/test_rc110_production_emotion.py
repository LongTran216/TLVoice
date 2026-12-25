from dataclasses import replace
import pytest
from vnvoice.autonomous import Production
from vnvoice.production_emotion import emotion_inputs, emotion_kwargs
from vnvoice.batch_production import input_signatures

def test_opt_in(tmp_path):
    c=Production('source','work')
    assert emotion_kwargs(c,'source')=={}
    c=replace(c,transfer_dynamics=True)
    assert emotion_kwargs(c,'source')['prosody_source']=='source'
    with pytest.raises(ValueError): emotion_inputs(replace(c,dub_alignment='off'))
    with pytest.raises(ValueError): emotion_inputs(replace(c,dub=False))

def test_retired_bank_does_not_affect_active_signature(tmp_path,monkeypatch):
    from vnvoice import db, emotional_dubbing
    source=tmp_path/'source';source.write_bytes(b'video')
    bank=tmp_path/'bank';bank.write_text('{}')
    ref=tmp_path/'ref';ref.write_bytes(b'audio')
    monkeypatch.setattr(emotional_dubbing,'load_bank',lambda _: {'base':{'happy':'variant'}})
    monkeypatch.setattr(db,'get_voice',lambda _: {'reference_path':str(ref)})
    c=Production(str(source),str(tmp_path),emotion_bank=str(bank))
    sig=input_signatures(c)
    ref.write_bytes(b'changed audio')
    assert sig==input_signatures(c)
    # Active voice references remain part of the signature.
    from dataclasses import replace
    active=replace(c,voice='base')
    active_sig=input_signatures(active)
    ref.write_bytes(b'active voice changed again')
    assert active_sig!=input_signatures(active)
    assert emotion_kwargs(c,str(source))['emotion_bank']==str(bank)

def test_representative():
    from vnvoice.production_emotion import representative_cue
    from vnvoice.video_tools import Cue
    a=Cue(0,3000,'a',speaker='A'); b=Cue(1000,2000,'b',speaker='B'); c=Cue(4000,6500,'c',speaker='A')
    assert representative_cue([a,b,c],'A') is c
    assert representative_cue([a,b],'A') is None
