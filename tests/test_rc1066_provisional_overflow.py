from dataclasses import replace
import pytest
from vnvoice.character_director import Segment
from vnvoice.story_dynamic_identity import inspect_identities, is_provisional
from vnvoice.story_unified import CharacterIndex
from vnvoice.story_scene_ai import scene_review, ContextTooLarge
from vnvoice.story_project_memory import valid_name
from test_rc1066_cognitive_scene import build

U='Chưa xác định'

def run(rows, request, **kw):
    source=''.join(r.text for r in rows)
    return scene_review(source,rows,endpoint='x',model='x',probe=False,request=request,**kw)

def anon_reply(p):
    return {'results':[{'id':a['target'],'speaker':a['label'],'evidence':[{'id':a['evidence_row'],'quote':a['quote']}]} for a in p.get('anonymous_candidates',[])]}

def test_direct_descriptor_and_two_blind_passes():
    r=build([('dialogue','“Ngươi đừng chạy lung tung nữa!”'),('narration',' Cô gái lo lắng nhắc nhở.')]);seen=[]
    def fn(e,m,p,**kw):
        seen.append(p);return anon_reply(p)
    out,stats=run(r,fn)
    assert len(seen)==2 and seen[0]['anonymous_candidates']==seen[1]['anonymous_candidates']
    assert is_provisional(out[0].speaker) and out[0].review=='suggested' and out[0].method=='context-anonymous-direct'
    assert stats['anonymous_accepted']==1 and stats['accepted']==1 and not valid_name(out[0].speaker)
    assert r[0].speaker==U and ''.join(x.text for x in out)==''.join(x.text for x in r)

@pytest.mark.parametrize('mode',['invent','wrong_citation','disagree','other_target'])
def test_provisional_reject(mode):
    r=build([('dialogue','“Đi!”'),('narration',' Cô gái lo lắng nhắc nhở.'),('dialogue','“Được.”')])
    def fn(e,m,p,**kw):
        reply=anon_reply(p)
        if not reply['results']:return reply
        v=reply['results'][0]
        if mode=='invent':v['speaker']+=' giả'
        if mode=='wrong_citation':v['evidence'][0]['quote']='Cô gái'
        if mode=='disagree' and kw['verify']:v['speaker']=None
        if mode=='other_target':v['id']=2
        return reply
    out,stats=run(r,fn);assert stats['accepted']==0 and out==r

@pytest.mark.parametrize('before,after',[('Cô gái định nói: ',''),('','\nCô gái nói.'),('Cô gái nói: ',' La Thiên đáp.'),('',' Cô gái nói: ')])
def test_no_unqualified_descriptor(before,after):
    r=build([('narration',before),('dialogue','“Đi!”'),('narration',after)])
    out,stats=run(r,lambda e,m,p,**k:anon_reply(p));assert stats['anonymous_accepted']==0

def test_same_descriptor_separate_identity_anchors():
    r=build([('narration','Cô gái nói: '),('dialogue','“Đi!”'),('narration','\n***\nCô gái nói: '),('dialogue','“Đừng!”')])
    out,stats=run(r,lambda e,m,p,**k:anon_reply(p));assert stats['anonymous_accepted']==2 and out[1].speaker!=out[3].speaker
    other=build([('narration','Cô gái nói: '),('dialogue','“Về!”')]);out2,_=run(other,lambda e,m,p,**k:anon_reply(p));assert out2[1].speaker!=out[1].speaker

def test_confirmed_unchanged():
    r=build([('narration','Cô gái nói: '),('dialogue','“Đi!”')]);r[1].speaker='Lý Tuyết Nhi';r[1].review='confirmed'
    out,stats=run(r,lambda *a,**k:pytest.fail('No AI needed'));assert out==r

def test_overflow_splits_and_processes_all_targets():
    r=build([('dialogue','“Đi!”'),('narration','\n'),('dialogue','“Về!”'),('narration','\n'),('dialogue','“Chờ!”')]);attempt=[]
    def fn(e,m,p,**kw):
        attempt.append(tuple(p['targets']))
        if len(p['targets'])>1:raise ContextTooLarge(5000,4096)
        return {'results':[]}
    out,stats=run(r,fn,context_limit=4096)
    assert out==r and stats['completed_targets']==3 and stats['remaining_targets']==0 and not stats['failed']
    assert stats['calls']==3 and stats['overflow_replanned_groups']==2
    assert sorted(x[0] for x in attempt if len(x)==1)==[0,2,4]

def test_irreducible_target_does_not_block_next_scene():
    r=build([('dialogue','“Đi!”'),('narration','***'),('dialogue','“Về!”')]);calls=[]
    def fn(e,m,p,**kw):
        calls.append(p['targets'])
        if 0 in p['targets']:raise ContextTooLarge(5000,4096)
        return {'results':[]}
    out,stats=run(r,fn,context_limit=4096,chronological=True)
    assert stats['failed'] and stats['overflow_unprocessed_targets']==1 and stats['completed_targets']==1 and stats['remaining_targets']==1
    assert stats['calls']==1 and [2] in calls and out==r

def test_singleton_reduces_context_without_truncation():
    r=build([('narration','A.'),('narration','B.'),('dialogue','“Đi!”'),('narration','C.'),('narration','D.')]);seen=[]
    def fn(e,m,p,**kw):
        seen.append(p['context'])
        if len(p['context'])>3:raise ContextTooLarge(5000,4096)
        return {'results':[]}
    out,stats=run(r,fn,context_limit=4096)
    assert stats['completed_targets']==1 and not stats['failed'] and stats['calls']==1
    assert [x['id'] for x in seen[-1]]==[1,2,3] and seen[-1][1]['text']==r[2].text

def test_budget_after_split():
    r=build([('dialogue','“Đi!”'),('dialogue','“Về!”')])
    def fn(e,m,p,**kw):
        if len(p['targets'])>1:raise ContextTooLarge(5000,4096)
        return {'results':[]}
    _,stats=run(r,fn,budget=1);assert stats['budget_exhausted'] and stats['calls']==1 and stats['remaining_targets']==1
