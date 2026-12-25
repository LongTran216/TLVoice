import pytest
from test_rc618_pause_screen import audio
from vnvoice.narration_quality import review_narration
from vnvoice.speech_verification import compare_transcript, retry_reviewed_chunks

@pytest.mark.parametrize('runs', [[(0,2),(500,1)],[(500,1),(0,2)]])
def test_edge_only_no_asr(tmp_path,monkeypatch,runs):
    p=audio(tmp_path/'a.wav',runs)
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',lambda *a,**kw:pytest.fail('unnecessary ASR'))
    r=review_narration(['Xin chào mọi người.'],[p],selective_asr=True)
    assert r['flagged']==1 and r['asr_checked']==0 and r['asr_skipped_edge_only']==1
    assert r['chunks'][0]['asr_skipped']=='edge_pause_listen'

def test_edge_with_full_report(tmp_path):
    p=audio(tmp_path/'a.wav',[(0,2),(500,1)])
    text='Xin chào mọi người.'
    r=review_narration([text],[p],selective_asr=True,transcript_report={'model':'m','chunks':[dict(chunk=1,**compare_transcript(text,text))]})
    assert r['asr_reused_full_review']==1 and r['asr_skipped_edge_only']==0

def test_wrong_expected_blocks_retry(tmp_path):
    p=tmp_path/'a.wav';p.write_bytes(b'original')
    with pytest.raises(ValueError):
        retry_reviewed_chunks(['abc'],[p],{'model':'m','chunks':[dict(chunk=1,**compare_transcript('wrong','x'))]},synthesize=lambda *a:pytest.fail('wrong text'),acceptable=lambda p:True)
    assert p.read_bytes()==b'original'

def test_wrong_expected_blocks_dubbing(tmp_path):
    from vnvoice.video_tools import Cue
    from vnvoice.dubbing_quality import review_dubbing
    with pytest.raises(ValueError):
        review_dubbing([Cue(0,1000,'abc')],[tmp_path/'a.wav'],[''],tmp_path,synthesize=None,normalize=None,validate=None,reviewer=lambda *a,**kw:{'model':'m','chunks':[dict(chunk=1,**compare_transcript('wrong','x'))]})
