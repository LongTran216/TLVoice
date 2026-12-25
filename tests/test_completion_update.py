from vnvoice.video_tools import Cue
from vnvoice.speech_verification import retry_reviewed_chunks
import pytest


@pytest.mark.parametrize('cer,expected',[(.1,b'new'),(.8,b'old')])
def test_retry(tmp_path,cer,expected):
    p=tmp_path/'a.wav';p.write_bytes(b'old')
    report={'model':'medium','chunks':[{'chunk':1,'cer':.5,'review':True}]}
    result=retry_reviewed_chunks(['a'],[str(p)],report,synthesize=lambda t,p:p.write_bytes(b'new'),acceptable=lambda p:True,reviewer=lambda *a,**kw:{'model':'medium','chunks':[{'cer':cer,'observed':'a','review':False}]})
    assert p.read_bytes()==expected and len(list(tmp_path.iterdir()))==1
    assert result['chunks'][0]['retry']==('accepted' if cer<.5 else 'kept original')
