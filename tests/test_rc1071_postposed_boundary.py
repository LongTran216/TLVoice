"""RC1071 source attribution and native context anchor admission."""
import unittest
from types import SimpleNamespace as S
from test_rc1067_dual_upgrade import story,word,row
import test_rc1067_dual_upgrade as fixtures
from vnvoice.story_postposed_attribution import resolve_postposed,resolve_private_thoughts
from vnvoice.story_source_ownership import Witness
from vnvoice.story_unified import CharacterIndex,UNKNOWN
from vnvoice.context_boundary_guard import BoundaryGuard

def idx(rows):
    return CharacterIndex(rows,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False)

class Source(unittest.TestCase):
    def assert_proof(self,rows,p,i,name):
        self.assertEqual(p[i]['actor'],name)
        self.assertEqual(rows[i].speaker,name);self.assertEqual(rows[i].review,'suggested')
        src=''.join(r.text for r in rows)
        self.assertTrue(all(src[w['start']:w['end']]==w['quote'] for w in p[i]['witnesses']))
    def test_completed_clause(self):
        r=story('“Ta đi.”',' La Thiên nhịn không được cười nói.')
        self.assert_proof(r,resolve_postposed(r,idx(r),{}),0,'La Thiên')
    def test_prefix_before_reaction(self):
        r=story('“Ngươi đi đi.”',' La Thiên hung hăng nói, sau đó quay người.')
        self.assert_proof(r,resolve_postposed(r,idx(r),{}),0,'La Thiên')
    def test_actual_continuation(self):
        r=story('“Ta đi.”',' La Thiên hai mắt nhắm lại, nói tiếp: ','“Ngươi ở lại.”')
        self.assert_proof(r,resolve_postposed(r,idx(r),{}),0,'La Thiên')
    def test_non_continuation_colon(self):
        r=story('“Ta đi.”',' La Thiên đứng dậy, nói: ','“Ngươi ở lại.”')
        self.assertNotIn(0,resolve_postposed(r,idx(r),{}))
    def test_other_subject_not_promoted(self):
        r=story('“Ta đi.”',' La Thiên nhìn La Lâm, La Lâm trả lời: ','“Ngươi ở lại.”')
        self.assertNotIn(0,resolve_postposed(r,idx(r),{}))
    def test_conflicting_pre(self):
        r=story('La Lâm nói: ','“Ta đi.”',' La Thiên hung hăng nói.')
        self.assertFalse(resolve_postposed(r,idx(r),{}))
    def test_vocative(self):
        r=story('“La Thiên, ngươi đi đi.”',' La Thiên hung hăng nói.')
        self.assertFalse(resolve_postposed(r,idx(r),{}))
    def test_manual(self):
        r=story('“Ta đi.”',' La Thiên hung hăng nói.')
        r[0].speaker='La Lâm';r[0].review='confirmed';r[0].method='manual'
        self.assertFalse(resolve_postposed(r,idx(r),{}));self.assertEqual(r[0].speaker,'La Lâm')
    def test_hypothetical(self):
        r=story('“Ta đi.”',' La Thiên định nói.')
        self.assertFalse(resolve_postposed(r,idx(r),{}))
    def test_new_registry_name(self):
        r=story('“Ta đi.”',' An Thuần Thuần duỗi ngón út ra, rất nghiêm túc nói.')
        facts={10:Witness('An Thuần Thuần',0,0,'')}
        self.assert_proof(r,resolve_postposed(r,idx(r),facts),0,'An Thuần Thuần')
    def test_private(self):
        r=story('La Thiên trong lòng âm thầm hưng phấn: ','“Tốt quá!”')
        self.assert_proof(r,resolve_private_thoughts(r,idx(r),{}),1,'La Thiên')
        self.assertEqual(r[1].subtype,'thought')
    def test_private_no_implicit_owner(self):
        r=story('La Thiên nhìn La Lâm. Trong lòng hắn hưng phấn: ','“Tốt quá!”')
        self.assertFalse(resolve_private_thoughts(r,idx(r),{}))
    def test_private_another_actor(self):
        r=story('La Thiên nhìn La Lâm, trong lòng hưng phấn: ','“Tốt quá!”')
        self.assertFalse(resolve_private_thoughts(r,idx(r),{}))
    def test_private_not_feeling_alone(self):
        r=story('La Thiên vui vẻ: ','“Tốt quá!”')
        self.assertFalse(resolve_private_thoughts(r,idx(r),{}))

def old(weak=False):
    return [row(2,3,'先前',[word(2,2.49,'先'),word(2.49,2.96,'前',.55 if weak else .96)]),
            row(4,5,'后末',[word(4.05,4.55,'后'),word(4.55,5,'末')])]
def view(left='前',right='后'):
    return [row(.1,2.15,left+'中'+right,[word(.1,.55,left),word(.65,1.55,'中'),word(1.65,2.15,right)])]

class Boundary(unittest.TestCase):
    def compare(self,decoded,original=None):
        return BoundaryGuard(old() if original is None else original).compare(decoded,2.4,4.6,3.,4.)
    def test_match(self):
        self.assertEqual(self.compare(view()),dict(compared=2,matches=2,conflicts=0,blocked=False))
    def test_conflict(self):
        self.assertTrue(self.compare(view(left='错'))['blocked'])
    def test_weak_anchor(self):
        self.assertEqual(self.compare(view(left='错'),old(weak=True)),dict(compared=1,matches=1,conflicts=0,blocked=False))
    def test_no_anchor(self):
        self.assertFalse(self.compare(view(left='错'),[])['blocked'])
    def test_conflicting_uncertain_decode(self):
        r=view(left='错');r[0].avg_logprob=-.8
        self.assertFalse(self.compare(r)['blocked'])
    def test_timing_different_not_contradiction(self):
        r=view(left='错');r[0].words[0].start=.22
        self.assertFalse(self.compare(r)['blocked'])
    def test_ambiguous_duplicate_pairs(self):
        r=old();r.append(r[0])
        self.assertFalse(self.compare(view(left='错'),r)['blocked'])

class Integrated(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.Recovery();self.fixture.setUp();self.addCleanup(self.fixture.tmp.cleanup)
    def run_case(self,first_bad=False,second_bad=False):
        class Model:
            calls=0
            def transcribe(self,audio,**kwargs):
                self.calls+=1
                if self.calls==1:return [],S(language='zh')
                return view(left='错' if (self.calls==2 and first_bad) or (self.calls==3 and second_bad) else '前'),S(language='zh')
        m=Model();pending=[];original=old()
        out,report=self.fixture.run_recovery(m,[(32000,80000)],original,contextual_native_retry=True,context_boundary_guard=True,pending=pending)
        self.assertIn(original[0],out);self.assertIn(original[1],out)
        return [r for r in out if r not in original],report,m.calls,pending
    def test_integrated_first_conflict(self):
        out,r,n,p=self.run_case(first_bad=True)
        self.assertFalse(out);self.assertEqual(n,2);self.assertEqual(r['context_boundary_skipped_confirmations'],1);self.assertTrue(p)
    def test_integrated_second_conflict(self):
        out,r,n,p=self.run_case(second_bad=True)
        self.assertFalse(out);self.assertEqual(n,3);self.assertEqual(r['context_boundary_conflicts'],1);self.assertTrue(p)
    def test_integrated_success(self):
        out,r,n,p=self.run_case()
        self.assertEqual(n,3);self.assertEqual(len(out),1);self.assertEqual(out[0].text,'中')
        self.assertAlmostEqual(out[0].start,3.05);self.assertAlmostEqual(out[0].end,3.95)
        self.assertEqual(r['context_boundary_conflicts'],0)
if __name__=='__main__':unittest.main()
