from vnvoice.translation_quality import matching_terms, missing_terms
from vnvoice.contextual_translation import context_rows, instructions
from vnvoice.video_tools import Cue


def test_source_latin_boundaries():
    assert matching_terms('Android and Anhn', {'An':'An'}) == []
    assert matching_terms('角色An来了', {'An':'An'}) == [('An','An')]


def test_source_numeric_boundaries():
    assert matching_terms('123', {'12':'mười hai'}) == []
    assert matching_terms('第12章', {'12':'mười hai'}) == [('12','mười hai')]


def test_target_numeric_boundaries():
    assert missing_terms('编号', '123', {'编号':'12'}) == [('编号','12')]
    assert not missing_terms('编号', 'số 12', {'编号':'12'})


def test_normalized_longest_match():
    assert matching_terms('Ân', {'A\u0302':'A','Ân':'Ân'}) == [('Ân','Ân')]


def test_truncated_context_explicit():
    cues = [Cue(0,1000,'x'*301,speaker='A'), Cue(1000,2000,'y',speaker='A')]
    row = context_rows(cues,[1],{0:'z'*301})['context_before'][0]
    assert row['source_truncated'] and row['translation_truncated']
    assert len(row['source']) == len(row['translation']) == 300
    assert 'source_truncated' in instructions()


def test_trim_preserves_exact_example():
    from vnvoice.smart_translation import trim_context, estimate
    import json
    cues = [Cue(i*1000,(i+1)*1000,t,speaker=s) for i,(t,s) in enumerate([('repeat','A'),('generic','B'),('x'*300,'A'),('repeat','A'),('new','B')])]
    content = {'lines':[{'id':3,'text':'repeat'},{'id':4,'text':'new'}], 'speaker_examples':[{'id':0,'source':'repeat','translation':'lặp'},{'id':1,'source':'generic','translation':'x'*300}], 'context_before':[{'id':2,'source':'x'*300}], 'context_after':[], 'context_between':[]}
    minimal = dict(content, speaker_examples=content['speaker_examples'][:1], context_before=[])
    budget = (estimate('system')+estimate(json.dumps(minimal,ensure_ascii=False,separators=(',',':')))+512+1)/.9
    assert not trim_context(content,cues,[3,4],'system',budget)
    assert [r['id'] for r in content['speaker_examples']] == [0]
    assert content['context_before'] == []
    assert content['lines'] == minimal['lines']


def test_trim_never_removes_requested_lines():
    from vnvoice.smart_translation import trim_context
    cues=[Cue(0,1000,'x'*500,speaker='A')]
    content={'lines':[{'id':0,'text':cues[0].text}], 'speaker_examples':[], 'context_before':[], 'context_after':[], 'context_between':[]}
    assert trim_context(content,cues,[0],'system',100)
    assert content['lines'][0]['text']==cues[0].text
