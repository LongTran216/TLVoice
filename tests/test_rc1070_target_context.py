"""Tests for two-pass target packing and medium context projection."""
import hashlib
import unittest
from types import SimpleNamespace as S
from test_rc1067_dual_upgrade import story,word,row
import test_rc1067_dual_upgrade as fixtures
from vnvoice.story_scene_ai import uncertainty_first_plan,local_ownership_scope,narrative_context
from vnvoice.story_narrative_v2 import target,validate,review
from vnvoice.story_memory import UNKNOWN

class Planning(unittest.TestCase):
    def fixture(self):
        r=story(*[v for i in range(20) for v in ('La Lâm bước tới. ','“Câu %d.”'%i)])
        for i in range(1,len(r),4):r[i].speaker='La Lâm';r[i].review='suggested'
        return r
    def test_gain_and_no_dropped_targets(self):
        r=self.fixture()
        plans,stats=uncertainty_first_plan(r,2000,4,4,target_filter=target)
        self.assertEqual(stats['mode'],'uncertainty_partition')
        self.assertGreater(stats['planned_unresolved_gain'],0)
        self.assertEqual(sorted(i for _,_,ids in plans for i in ids),list(range(1,len(r),2)))
        self.assertTrue(all(r[i].speaker==UNKNOWN for _,_,ids in plans[:2] for i in ids))
        self.assertEqual([ids[0] for _,_,ids in plans[:2]],sorted(ids[0] for _,_,ids in plans[:2]))
    def test_full_budget_original(self):
        r=self.fixture();plans,stats=uncertainty_first_plan(r,2000,4,200,target_filter=target)
        self.assertEqual(stats['mode'],'mixed');self.assertEqual(stats['planned_unresolved_gain'],0)
    def test_selected_and_confirmed(self):
        r=self.fixture();r[3].review='confirmed';allowed={id(r[i]) for i in (1,3,5,7,9)}
        plans,_=uncertainty_first_plan(r,2000,2,2,target_filter=lambda x:target(x) and id(x) in allowed)
        self.assertEqual(sorted(i for _,_,ids in plans for i in ids),[1,5,7,9])
    def test_ownership_scope_local_vs_remote(self):
        r=story('La Lâm nói: ','“Ta đi.”','La Thiên quát: ','“Dừng lại!”','Người kia giật mình.')
        ctx=narrative_context(r,0,len(r),[3],2000)
        scope=local_ownership_scope(r,ctx,[3]);self.assertEqual(scope[3],[2,4])
        p=dict(context=ctx,targets=[3],ownership_scope={'3':scope[3]})
        digest=hashlib.sha256(''.join(x.text for x in r).encode()).hexdigest()
        def reply(name,j):
            return {'results':[dict(id=3,speaker=name,identity_type='name',evidence=[dict(id=j,quote=r[j].text.strip())])]}
        accepted,reason=validate(reply('La Lâm',0),p,r,digest)
        self.assertFalse(accepted);self.assertEqual(reason[3],'no_local_ownership_witness')
        accepted,reason=validate(reply('La Thiên',2),p,r,digest)
        self.assertTrue(accepted);self.assertEqual(reason[3],'accepted')
    def test_remote_identity_plus_local_witness(self):
        r=story('La Lâm bước tới. ','“Ta đi.”','Vị thiếu niên quay lại nói: ','“Dừng lại!”')
        ctx=narrative_context(r,0,len(r),[3],2000)
        p=dict(context=ctx,targets=[3],ownership_scope={'3':local_ownership_scope(r,ctx,[3])[3]})
        res={'results':[dict(id=3,speaker='La Lâm',evidence=[dict(id=0,quote='La Lâm bước tới.'),dict(id=2,quote='Vị thiếu niên quay lại nói:')])]}
        accepted,_=validate(res,p,r,'123')
        self.assertTrue(accepted)
    def test_no_future_scene(self):
        r=story('La Lâm nói: ','“Ta đi.”','\nChương 2\nLa Thiên nói: ','“Dừng lại!”')
        ctx=narrative_context(r,0,len(r),[1],2000)
        self.assertNotIn(2,local_ownership_scope(r,ctx,[1])[1])
    def test_both_blind_phases_receive_scope(self):
        r=story('La Lâm nói: ','“Ta đi.”')
        scopes=[]
        def provider(e,m,p,verify=False):
            scopes.append(p['ownership_scope'])
            return {'results':[dict(id=1,speaker='La Lâm',evidence=[dict(id=0,quote='La Lâm nói:')])]}
        out,stats=review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=provider)
        self.assertEqual(scopes,[{'1':[0]},{'1':[0]}])
        self.assertEqual(out[1].speaker,'La Lâm');self.assertEqual(out[1].review,'suggested')
        self.assertEqual(stats['verified_agreements'],1)

class ContextRecovery(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.Recovery();self.fixture.setUp();self.addCleanup(self.fixture.tmp.cleanup)
    def run_case(self,mode):
        before=[row(2,3,'Trước',[word(2,3,'Trước')]),row(4,5,'Sau',[word(4,5,'Sau')])]
        class Model:
            calls=0
            def transcribe(self,audio,**kwargs):
                self.calls+=1
                if self.calls==1:return [],S(language='vi')
                start=.57 if mode=='crossing' else .65
                text=' sai' if mode=='disagree' and self.calls==3 else ' đi'
                if mode=='timing' and self.calls==3:start=.8
                return [row(.04,2.15,'Trước'+text+' sau',[word(.04,.55,'Trước'),word(start,1.55,text),word(1.65,2.15,' sau')])],S(language='vi')
        engine=Model();pending=[]
        out,report=self.fixture.run_recovery(engine,[(32000,80000)],before,contextual_native_retry=True,pending=pending)
        self.assertIn(before[0],out);self.assertIn(before[1],out)
        return [x for x in out if x not in before],report,engine.calls,pending
    def test_projection_accepts_only_core(self):
        out,report,calls,pending=self.run_case('good')
        self.assertEqual(calls,3);self.assertEqual(report['context_native_recovered'],1)
        self.assertEqual(len(out),1);self.assertEqual(out[0].text.strip(),'đi')
        self.assertAlmostEqual(out[0].start,3.05);self.assertAlmostEqual(out[0].end,3.95)
        self.assertFalse(pending)
    def test_crossing_word_abstains(self):
        out,report,calls,pending=self.run_case('crossing')
        self.assertFalse(out);self.assertEqual(calls,2);self.assertTrue(pending)
    def test_text_disagreement(self):
        out,report,calls,pending=self.run_case('disagree')
        self.assertFalse(out);self.assertEqual(calls,3);self.assertEqual(report['context_native_unconfirmed'],1);self.assertTrue(pending)
    def test_timing_disagreement(self):
        out,report,calls,pending=self.run_case('timing')
        self.assertFalse(out);self.assertEqual(calls,3);self.assertTrue(pending)
if __name__=='__main__':unittest.main()
