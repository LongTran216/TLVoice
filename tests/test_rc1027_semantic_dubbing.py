import pytest
from types import SimpleNamespace
from vnvoice import speech_verification as sv
from vnvoice.dubbing_quality import review_dubbing
from test_rc139_verification_cache import fake

@pytest.mark.parametrize('expected,observed,reason',[
    ('không ăn','khôngăn','word_boundary_mismatch'),
    ('now here','nowhere','word_boundary_mismatch'),
    ('-5','5','numeric_marker_mismatch'),
    ('50%','50','numeric_marker_mismatch'),
    ('1.5','15','numeric_marker_mismatch'),
    ('12:30','1230','numeric_marker_mismatch'),
])
def test_zero_cer_not_semantic_agreement(expected,observed,reason):
    row=sv.compare_transcript(expected,observed)
    assert row['cer']==0 and row['review'] and reason in row['review_reasons']

@pytest.mark.parametrize('expected,observed',[
    ('Xin chào!','xin chào'), ('Đi, đi đi!','đi đi đi'),
    ('12.34','12,34'), ('Xin  chào','Xin chào'), ('XIN CHÀO','xin chào'),
])
def test_presentation_is_not_content_error(expected,observed):
    assert not sv.compare_transcript(expected,observed)['review']

def test_manual_lexical_review_preserves_retry_budget():
    rows=[sv.compare_transcript('-5','5'),sv.compare_transcript('Xin chào','sai')]
    assert sv.select_quality_retries(rows)==[1]
    assert rows[0]['review'] and 'listen first' in rows[0]['retry']

def test_lower_cer_cannot_hide_numeric_disagreement():
    old=sv.compare_transcript('-5','sai'); new=sv.compare_transcript('-5','5')
    assert not sv.repair_content_improves('-5',old,new,True)
    assert 'lexical' in old['retry_guard']

def test_final_callback_change_rejects_report(fake):
    audio,_,_=fake
    with pytest.raises(ValueError,match='Audio đã thay đổi'):
        sv.review_chunks(['Xin chào'],[audio],progress=lambda *a:audio.write_bytes(b'changed'))

def test_prior_clip_changed_by_later_progress(fake):
    audio,_,_=fake
    other=audio.with_name('other.wav'); other.write_bytes(b'other')
    def progress(i,n,msg):
        if i==2: audio.write_bytes(b'changed')
    with pytest.raises(ValueError,match='Audio đã thay đổi'):
        sv.review_chunks(['Xin chào']*2,[audio,other],progress=progress)

def test_injected_read_only_review_rejects_changed_file(tmp_path):
    audio=tmp_path/'a.wav'; audio.write_bytes(b'audio')
    def review(texts,paths,**kw):
        audio.write_bytes(b'changed')
        return dict(model='m',chunks=[dict(chunk=1,**sv.compare_transcript('Xin chào','Xin chào'))])
    with pytest.raises(ValueError,match='Audio đã thay đổi'):
        review_dubbing([SimpleNamespace(text='Xin chào')],[audio],['v'],tmp_path,
                       synthesize=None,normalize=None,validate=None,reviewer=review)

def test_cache_recomputes_lexical_review(tmp_path,fake):
    audio,_,counts=fake
    sv.review_chunks(['Xin chào'],[audio],checkpoint_dir=tmp_path)
    report=sv.review_chunks(['Xinchào'],[audio],checkpoint_dir=tmp_path)
    assert report['cache_hits']==1 and counts['calls']==1
    assert report['chunks'][0]['review']


def test_density_warning_before_tts_uses_next_cue_and_speed():
    from vnvoice.pre_dub_timing import preflight
    from vnvoice.video_tools import Cue
    cues=[Cue(0,200,'Một hai ba bốn năm sáu bảy tám'),Cue(1000,2000,'Vâng')]
    assert preflight(cues,'',2000,speech_speed=1)['duration_risks']==[dict(row=1,units=8,available_ms=1000)]
    assert not preflight(cues,'',2000,speech_speed=1.6)['duration_risks']
    assert cues[0].end_ms==200


def test_density_warning_uses_available_gap_and_no_video():
    from vnvoice.pre_dub_timing import preflight
    from vnvoice.video_tools import Cue
    cues=[Cue(0,200,'Một hai ba bốn năm sáu bảy tám')]
    assert not preflight(cues,'',3000,speech_speed=1)['duration_risks']
    assert not preflight(cues,'',0,speech_speed=1)['duration_risks']
