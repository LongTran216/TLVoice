"""Frame-accurate natural TTS scheduling and verified reference identity reuse."""
import os
from threading import Event
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, service, narration_content_cache as c, source_digest_memo as memo
from vnvoice.video_tools import Cue

RATE=24000


def setup_clips(monkeypatch, lengths):
    values={str(i): np.full(n, 1000+i*100, dtype=np.int16) for i,n in enumerate(lengths)}
    def synth(text, path, **kwargs):
        sf.write(path, values[text], RATE, subtype='PCM_16')
    monkeypatch.setattr(service,'synthesize',synth)
    return values


def render(tmp_path, cues, duration, **kwargs):
    path=tmp_path/'out.wav'; report={}
    d.render_subtitle_dubbing(cues,str(path),target_duration_ms=duration,
                              alignment_mode='natural_no_overlap',timing_out=report,**kwargs)
    return path,report


def spans(report):
    return [(r['timing_authority']['sample_span']['start_frame'],
             r['timing_authority']['sample_span']['end_frame']) for r in report['rows']]


def review(tmp_path,cues,duration,**kwargs):
    return d.render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),target_duration_ms=duration,
                                     alignment_mode='natural_no_overlap',review_only=True,verify_fit=True,**kwargs)

@pytest.mark.parametrize('n',[2,12,24])
def test_exact_fit_no_cumulative_rounding(tmp_path,monkeypatch,n):
    # Repeated fractional-ms clips: 12.5 ms exact, 13 ms on old clock.
    values=setup_clips(monkeypatch,[300]*n)
    cues=[Cue(i, i+1, str(i)) for i in range(n)]
    duration=n*300//24
    expected=[(i*300,(i+1)*300) for i in range(n)]
    r=review(tmp_path,cues,duration)
    assert all(row['status']!='review' for row in r['rows'])
    assert spans(r)==expected
    p,x=render(tmp_path,cues,duration)
    assert spans(x)==expected
    assert all(row['actual_speed']==1 for row in x['rows'])
    assert all(type(row['shift_ms']) is int for row in x['rows']+r['rows'])
    np.testing.assert_array_equal(sf.read(p,dtype='int16')[0],np.concatenate(list(values.values())))


def test_exact_clock_keeps_real_gap(tmp_path,monkeypatch):
    setup_clips(monkeypatch,[301,311,300])
    cues=[Cue(0,1,'0'),Cue(1,2,'1'),Cue(40,41,'2')]
    p,r=render(tmp_path,cues,60)
    assert spans(r)==[(0,301),(301,612),(960,1260)]
    x=sf.read(p,dtype='int16')[0]
    assert np.all(x[612:960]==0) and np.all(x[1260:]==0)
    assert spans(review(tmp_path,cues,60))==spans(r)


def test_true_overflow_one_frame_fails_closed(tmp_path,monkeypatch):
    setup_clips(monkeypatch,[300,301])
    cues=[Cue(0,1,'0'),Cue(1,2,'1')]
    p=tmp_path/'out.wav'; p.write_bytes(b'previous')
    assert review(tmp_path,cues,25)['rows'][1]['status']=='review'
    with pytest.raises(ValueError,match='vượt cuối video'):
        render(tmp_path,cues,25)
    assert p.read_bytes()==b'previous'


def test_final_review_callback_cancel(tmp_path,monkeypatch):
    setup_clips(monkeypatch,[300])
    event=Event()
    def progress(done,total,message):
        if done==total: event.set()
    with pytest.raises(InterruptedError):
        review(tmp_path,[Cue(0,1,'0')],20,cancel=event,progress=progress)


@pytest.fixture
def fingerprints(tmp_path,monkeypatch):
    p=tmp_path/'voice.wav'; p.write_bytes(b'aaaa')
    monkeypatch.setattr(memo,'_entries',memo.OrderedDict())
    calls=[]; old=c.digest_file
    def count(path,cancel=None):
        calls.append(path)
        return old(path,cancel)
    monkeypatch.setattr(c,'digest_file',count)
    return p,calls


def test_reference_unchanged_hash_only_once(fingerprints):
    p,calls=fingerprints
    assert c.reference_fingerprint(p)==c.reference_fingerprint(p)
    assert len(calls)==1


def test_reference_change_invalidates(fingerprints):
    p,calls=fingerprints
    first=c.reference_fingerprint(p); stamp=p.stat()
    p.write_bytes(b'bbbb'); os.utime(p,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
    assert c.reference_fingerprint(p)!=first and len(calls)==2


def test_reference_without_token_hashes_again(fingerprints,monkeypatch):
    p,calls=fingerprints
    monkeypatch.setattr(memo,'change_token',lambda p: None)
    assert c.reference_fingerprint(p)==c.reference_fingerprint(p)
    assert len(calls)==2


def test_reference_change_token_even_if_signature_unchanged(fingerprints,monkeypatch):
    from vnvoice import voice_reference_quality as q
    p,calls=fingerprints; signature=q.reference_signature(p); token=[1]
    monkeypatch.setattr(q,'reference_signature',lambda p: signature)
    monkeypatch.setattr(memo,'change_token',lambda p: token[0])
    first=c.reference_fingerprint(p)
    p.write_bytes(b'bbbb'); token[0]=2
    assert c.reference_fingerprint(p)!=first and len(calls)==2


def test_cancel_on_warm_reference(fingerprints):
    p,calls=fingerprints
    c.reference_fingerprint(p); event=Event(); event.set()
    with pytest.raises(InterruptedError): c.reference_fingerprint(p,event)
    assert len(calls)==1


def test_token_changed_during_hash(fingerprints,monkeypatch):
    p,calls=fingerprints; token=[1]
    monkeypatch.setattr(memo,'change_token',lambda p:token[0])
    old=c.digest_file
    def mutate(*args):
        result=old(*args); token[0]+=1; return result
    monkeypatch.setattr(c,'digest_file',mutate)
    with pytest.raises(RuntimeError,match='Mẫu giọng'):
        c.reference_fingerprint(p)
    assert not memo._entries
