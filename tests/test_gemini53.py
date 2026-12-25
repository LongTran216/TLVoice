import json
import pytest
from vnvoice import subtitle_ai as ai
from vnvoice.video_tools import Cue

def test_parse_lines():
    assert ai._parse_gemini_lines('```json\n[{"id":0,"text":"Xin chào"}]\n```', 1) == ['Xin chào']

def test_reject_misaligned():
    with pytest.raises(RuntimeError):
        ai._parse_gemini_lines('[{"id":2,"text":"Wrong"}]', 1)

def test_gemini_context_and_timing(monkeypatch):
    payloads=[]
    def fake(payload, key, model):
        payloads.append(payload)
        lines=json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
        return json.dumps([{'id':x['id'],'text':'Dịch '+x['text']} for x in lines])
    monkeypatch.setattr(ai,'_gemini_generate',fake)
    cues=[Cue(i*1000,i*1000+500,f'line{i}',960,970) for i in range(15)]
    result=ai.gemini_translate_cues(cues,'en','vi','fake','gemini-2.5-flash','film','xưng hô thân mật', batch_size=12)
    assert len(result)==15
    assert result[14].text=='Dịch line14'
    assert (result[3].start_ms,result[3].x,result[3].y)==(3000,960,970)
    assert len(payloads)==2
    assert 'xưng hô thân mật' in payloads[0]['systemInstruction']['parts'][0]['text']
    assert json.loads(payloads[1]['contents'][0]['parts'][0]['text'])['context_before']
