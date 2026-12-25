import random
import unicodedata
from types import SimpleNamespace
from vnvoice.contextual_translation import ContextHistory, context_rows


def reference(cues, ids, done):
    cutoff = max(0, min(ids)-4)
    key = lambda i: (cues[i].speaker, unicodedata.normalize('NFC', cues[i].text).strip())
    keys = {key(i) for i in ids if cues[i].speaker}
    speakers = {k[0] for k in keys}
    history = sorted((i for i in done if 0 <= i < cutoff), reverse=True)
    result, matched = [], set()
    for i in history:
        k = key(i)
        if k in keys and k not in matched:
            result.append(i); matched.add(k)
            if len(result) == 2: break
    seen = {cues[i].speaker for i in result}
    for i in history:
        s = cues[i].speaker
        if s in speakers and s not in seen:
            result.append(i); seen.add(s)
            if len(result) == 4: break
    return result


def test_sparse_resume_and_unicode_equivalence():
    rng = random.Random(716)
    cues = [SimpleNamespace(speaker=rng.choice(['','A','B','C','D','E']), text=rng.choice(['a','á','a\u0301',' z ','other'])) for _ in range(350)]
    index = ContextHistory(cues)
    for _ in range(500):
        ids = rng.sample(range(len(cues)),rng.randint(1,15))
        done = {i:str(i) for i in rng.sample(range(len(cues)),rng.randint(0,len(cues)))}
        actual = context_rows(cues,ids,done,history_index=index)
        assert [r['id'] for r in actual['speaker_examples']] == reference(cues,ids,done)
        assert actual == context_rows(cues,ids,done)


def test_live_checkpoint_updates_without_reindex():
    cues = [SimpleNamespace(speaker='A', text='repeat') for _ in range(20)]
    index = ContextHistory(cues)
    done = {0:'old',19:'future'}
    assert [r['id'] for r in context_rows(cues,[15],done,history_index=index)['speaker_examples']] == [0]
    done[8] = 'new'
    assert [r['id'] for r in context_rows(cues,[15],done,history_index=index)['speaker_examples']] == [8]
    del done[8]
    assert [r['id'] for r in context_rows(cues,[15],done,history_index=index)['speaker_examples']] == [0]
