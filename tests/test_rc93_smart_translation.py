import json, io, threading
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError
import pytest
from vnvoice import smart_translation as st, subtitle_ai as ai, gemini_adaptive as ga
from vnvoice.video_tools import Cue, write_ass, read_subtitles

@pytest.fixture(autouse=True)
def isolated(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    monkeypatch.setenv('VNVOICE_GEMINI_RPM','0')
    monkeypatch.delenv('VNVOICE_GEMINI_TPM',raising=False)
    monkeypatch.delenv('VNVOICE_GEMINI_RPD',raising=False)
    monkeypatch.setattr(ga,'MODEL_LIMITS',{})
    monkeypatch.setattr(st,'MODEL_LIMITS',ga.MODEL_LIMITS)


def cues(n=5):
    return [Cue(i*1200+1,i*1200+1159,f'第{i}句你好',x=800,y=900,karaoke=i%2==0,speaker='A') for i in range(n)]


def lines(payload):
    return json.loads(payload['contents'][0]['parts'][0]['text'])['lines']


def answer(ids):
    return json.dumps([{'id':i,'text':f'Xin chào {i}'} for i in ids])


def test_auto_and_global_ids(monkeypatch):
    calls=[]
    def fake(payload,*args,**kwargs):
        ids=[r['id'] for r in lines(payload)];calls.append(ids)
        return answer(reversed(ids))
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    source=cues(160)
    out=ai.gemini_translate_cues(source,'zh','vi','key')
    assert calls==[list(range(160))]
    assert out==[replace(c,text=f'Xin chào {i}') for i,c in enumerate(source)]


def test_only_missing_or_duplicate_ids_repaired(monkeypatch):
    calls=[]
    def fake(payload,*args,**kwargs):
        ids=[r['id'] for r in lines(payload)];calls.append(ids)
        if len(calls)==1:
            return json.dumps([{'id':4,'text':'Xin chào 4'},{'id':0,'text':'Xin chào 0'},{'id':2,'text':'bad'},{'id':2,'text':'other'},{'id':3,'text':'Xin chào 3'}])
        return answer(ids)
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    result=ai.gemini_translate_cues(cues(),'zh','vi','key')
    assert calls==[[0,1,2,3,4],[1,2]]
    assert [c.text for c in result]==[f'Xin chào {i}' for i in range(5)]


def test_invalid_duplicate_even_when_blank():
    assert st.parse_rows('[{"id":0,"text":""},{"id":0,"text":"A"},{"id":true,"text":"B"},{"id":1,"text":"C"}]',{0,1})=={1:'C'}


def test_truncated_output_repair(monkeypatch):
    calls=[]
    def fake(payload,*args,**kwargs):
        ids=[r['id'] for r in lines(payload)];calls.append(ids)
        if len(calls)==1: raise ai.GeminiTruncatedError('[{"id":0,"text":"Xin chào 0"},{"id":1,"text":"Xin chào 1"},{"id":2,"text":"dang')
        return answer(ids)
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    out=ai.gemini_translate_cues(cues(),'zh','vi','key')
    assert calls==[[0,1,2,3,4],[2,3,4]] and len(out)==5


def test_quota_failure_and_resume(monkeypatch,tmp_path):
    calls=[]
    def fail(payload,*args,**kwargs):
        ids=[r['id'] for r in lines(payload)];calls.append(ids)
        if len(calls)==1:return answer([0,3])
        raise ai.GeminiQuotaError('HTTP 429')
    monkeypatch.setattr(ai,'_gemini_generate',fail)
    source=cues()
    with pytest.raises(ai.GeminiQuotaError):ai.gemini_translate_cues(source,'zh','vi','private-key')
    files=list(tmp_path.rglob('*.json'));assert len(files)==1 and 'private-key' not in files[0].read_text()
    def good(payload,*args,**kwargs):
        ids=[r['id'] for r in lines(payload)];calls.append(ids);return answer(ids)
    monkeypatch.setattr(ai,'_gemini_generate',good)
    out=ai.gemini_translate_cues(source,'zh','vi','another-key',batch_size=2)
    assert calls[2:]==[[1],[2],[4]] and len(out)==5


def test_full_budget_guard(monkeypatch):
    monkeypatch.setattr(ai,'_gemini_generate',lambda *a,**k: pytest.fail('no network'))
    monkeypatch.setenv('VNVOICE_GEMINI_TPM','1000')
    with pytest.raises(RuntimeError,match='vượt ngân sách'):ai.gemini_translate_cues(cues(20),'zh','vi','key',strategy='full')


def test_web_bundle_preserves_metadata_and_rejects_wrong_source():
    source=cues(); bundle=st.export_bundle(source,'zh','vi','film','')
    result={'source_digest':bundle['source_digest'],'translations':json.loads(answer(reversed(range(len(source)))))}
    assert st.import_bundle(source,json.dumps(result))==[replace(c,text=f'Xin chào {i}') for i,c in enumerate(source)]
    with pytest.raises(ValueError):st.import_bundle([replace(source[0],speaker='B')]+source[1:],json.dumps(result))
    result['translations'][0]['id']=0
    with pytest.raises(ValueError):st.import_bundle(source,json.dumps(result))


def test_ass_roundtrip_with_centisecond_quantization(tmp_path):
    source=cues(); translated=[replace(c,text=f'Xin chào {i}',x=100,y=100,karaoke=False,speaker='WRONG') for i,c in enumerate(source)]
    dest=tmp_path/'translated.ass';write_ass(translated,dest)
    parsed=read_subtitles(dest)
    assert st.import_timed(source,list(reversed(parsed)),ass=True)==[replace(c,text=f'Xin chào {i}') for i,c in enumerate(source)]
    with pytest.raises(ValueError):st.import_timed(source,parsed[:-1],ass=True)
    with pytest.raises(ValueError):st.import_timed(source,[replace(parsed[0],start_ms=0)]+parsed[1:],ass=True)
    with pytest.raises(ValueError):st.import_timed([source[0],source[0]],parsed[:2],ass=True)


def test_no_counttokens_and_timeout(monkeypatch):
    calls=[]
    def fake(req,**kwargs):
        calls.append((req.full_url,kwargs['timeout']))
        return io.BytesIO(b'{"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"OK"}]}}]}')
    monkeypatch.setattr(ai,'urlopen',fake)
    monkeypatch.setattr(ga,'count_tokens',lambda *a:pytest.fail('extra countTokens request'))
    assert ai._gemini_generate({'systemInstruction':{'parts':[{'text':'test'}]}},'key','gemini-test')=='OK'
    assert len(calls)==1 and calls[0][0].endswith(':generateContent') and calls[0][1]==180


def test_retry_after_long_wait_and_safety(monkeypatch):
    def fake(*a,**k):raise HTTPError('url',429,'limit',{'Retry-After':'180'},io.BytesIO(b'{}'))
    monkeypatch.setattr(ai,'urlopen',fake)
    with pytest.raises(RuntimeError,match='120 giây'):ai._gemini_generate({},'key','gemini-test',sleeper=lambda _:pytest.fail('retry too early'))
    monkeypatch.setattr(ai,'urlopen',lambda *a,**k:io.BytesIO(b'{"candidates":[{"finishReason":"SAFETY","content":{"parts":[{"text":"bad"}]}}]}'))
    with pytest.raises(RuntimeError,match='SAFETY'):ai._gemini_generate({},'key','gemini-test')


def test_cancel_before_request(monkeypatch):
    cancel=threading.Event();cancel.set()
    monkeypatch.setattr(ai,'urlopen',lambda *a,**k:pytest.fail('network called'))
    with pytest.raises(InterruptedError):ai._gemini_generate({},'key','gemini-test',cancel=cancel)


def test_native_layout_and_bridge_wiring():
    text=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    assert 'self._subtitle_columns = _WorkspaceColumns(typography, effects, compact=True)' in text
    assert 'typography.setMaximumWidth(680)' not in text
    assert 'subtitle_basic.setMaximumWidth(680)' not in text
    assert 'self.columns.setDirection(direction)' in text
    assert 'web_import.clicked.connect(self._video_web_translation_import)' in text
    assert 'web_export.clicked.connect(self._video_web_translation_export)' in text
    assert 'strategy=self.video_translation_strategy.currentData()' in text


def test_migrate_locks_only_valid_unique():
    from vnvoice.speaker_director_pro import cue_keys
    source=cues(3)
    old=cue_keys(source)
    translated=[replace(c,text='Dịch '+str(i)) for i,c in enumerate(source)]
    new=cue_keys(translated)
    locks={old[0]:'A',old[1]:'wrong'}
    result, skipped=st.migrated_locks(source,translated,locks)
    assert result[new[0]]=='A' and new[1] not in result and skipped==0
    assert result[old[0]]=='A'
    with pytest.raises(ValueError):st.migrated_locks(source,[replace(translated[0],x=1)]+translated[1:],locks)
    overlapping=[Cue(0,1000,'甲',speaker='A'),Cue(0,1000,'乙',speaker='A')]
    after=[replace(c,text='Dịch') for c in overlapping]
    result,skipped=st.migrated_locks(overlapping,after,{cue_keys(overlapping)[0]:'A'})
    assert skipped==1 and cue_keys(after)[0] not in result


def test_no_rebuild_translation_table():
    text=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    fn=text.split('    def _video_translate_done(',1)[1].split('    def _refresh_dub_limit',1)[0]
    assert 'self.video_cues.item(row, 2).setText(cue.text)' in fn
    assert '_video_append_cue' not in fn and 'setRowCount' not in fn
    assert 'migrated_locks' in fn
