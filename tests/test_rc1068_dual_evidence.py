"""Focused tests for source utterances and native omission anchors."""
import unittest
import tempfile
import wave
from pathlib import Path
from types import SimpleNamespace as S

from vnvoice.character_director import Segment
from vnvoice.story_unified import UNKNOWN, CharacterIndex
from vnvoice.story_utterance_frame import resolve_utterance_frames, resolve_system_notices
from vnvoice.omission_evidence import verify_insertion,POLICY
from vnvoice.omission_recovery import recover_omissions
from vnvoice.video_tools import Cue

def story(*parts):
    rows=[];p=0
    for t in parts:
        q=t.startswith('“');rows.append(Segment(p,p+len(t),t,'dialogue' if q else 'narration',UNKNOWN if q else 'Người kể chuyện','unknown' if q else 'rule','pending' if q else 'confirmed','dialogue' if q else 'narration'));p+=len(t)
    return rows
def idx(r):return CharacterIndex(r,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False)
def w(a,b,t,p=.95):return S(start=a,end=b,word=t,probability=p)
def row(a,b,words,t=None):return S(start=a,end=b,text=t if t is not None else ''.join(x.word for x in words),words=words,avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.0)

class Frames(unittest.TestCase):
    def test_subject_object(self):
        for lead in ('La Thiên hăng hái, trên mặt tràn đầy vẻ ngạo mạn, chỉ vào La Lâm mắng: ','Mi tâm La Thiên siết chặt, trầm giọng nói: ','Nhìn ngọn núi, La Thiên xoa xoa tay, lẩm bẩm nói: '):
            with self.subTest(lead=lead):
                r=story(lead,'“Đi đi!”');p=resolve_utterance_frames(r,idx(r))
                self.assertEqual(r[1].speaker,'La Thiên')
                self.assertEqual(r[1].review,'suggested')
                self.assertEqual(''.join(x.text for x in r)[p[1]['witnesses'][0]['start']:p[1]['witnesses'][0]['end']],p[1]['witnesses'][0]['quote'])
    def test_post(self):
        r=story('“Đi đi!”',' La Thiên trừng mắt La Lâm nói.')
        self.assertEqual(resolve_utterance_frames(r,idx(r))[0]['actor'],'La Thiên')
    def test_ambiguity(self):
        for lead in ('La Thiên nhìn La Lâm đang nói: ','La Thiên nhìn La Lâm, La Lâm nói: ','La Thiên bảo La Lâm nói: ','Nếu La Thiên nói: ','La Thiên phảng phất đang nói: ','La Thiên chưa kịp nói: ','La Thiên nhìn La Lâm, hắn nói: '):
            with self.subTest(lead=lead):
                r=story(lead,'“Đi đi!”');self.assertFalse(resolve_utterance_frames(r,idx(r)))
    def test_named_address_and_lock(self):
        for text,lock in [('“La Thiên, đi đi!”',False),('“Đi đi!”',True)]:
            r=story('La Thiên trầm giọng nói: ',text)
            if lock:r[1].review='confirmed';r[1].speaker='La Lâm'
            self.assertFalse(resolve_utterance_frames(r,idx(r)))
    def test_post_next_line_not_speaker(self):
        r=story('“Đi đi!”','\nLa Thiên trừng mắt La Lâm nói.')
        self.assertFalse(resolve_utterance_frames(r,idx(r)))
    def test_system(self):
        r=story('“Đạt được nhiệm vụ, đưa thư, nhiệm vụ ban thưởng 30 điểm kinh nghiệm.”')
        self.assertEqual(resolve_system_notices(r,idx(r))[0]['actor'],'Hệ thống')
        self.assertEqual(r[0].subtype,'system')
    def test_system_not_dialogue(self):
        for t in ('“Hệ thống mẹ kiếp nhà ngươi!”','“Nhiệm vụ này có thưởng không?”','“Chúc mừng...”'):
            r=story(t);self.assertFalse(resolve_system_notices(r,idx(r)))
        r=story('La Thiên nói: ','“Đạt được nhiệm vụ, đưa thư, nhiệm vụ ban thưởng 30 điểm kinh nghiệm.”')
        self.assertFalse(resolve_system_notices(r,idx(r)))

class Anchors(unittest.TestCase):
    def setUp(self):
        self.old=row(0,2,[w(0,.7,'你'),w(1.2,2,'走')])
        self.a=[row(0,2,[w(0,.7,'你'),w(.75,1.15,'快'),w(1.2,2,'走')])]
        self.b=[row(0,2,[w(0,.68,'你'),w(.78,1.13,'快'),w(1.21,2,'走')])]
        self.spans=[(0,32000)]
    def test_positive(self):
        ev,status=verify_insertion(self.old,self.a,self.b,0,self.spans)
        self.assertEqual(status,'native_anchor_agreement');self.assertEqual(ev[0]['token'],'快')
        self.assertAlmostEqual(ev[0]['start'],.78)
    def test_split_rows(self):
        b=[row(0,.7,[w(0,.68,'你')]),row(.78,2,[w(.78,1.13,'快'),w(1.21,2,'走')])]
        self.assertTrue(verify_insertion(self.old,self.a,b,0,self.spans)[0])
    def test_wrong_location(self):
        b=[row(0,2,[w(0,.35,'你'),w(.35,.65,'快'),w(1.2,2,'走')])]
        self.assertFalse(verify_insertion(self.old,b,b,0,self.spans)[0])
    def test_no_vad(self):
        self.assertFalse(verify_insertion(self.old,self.a,self.b,0,[(0,11200),(19200,32000)])[0])
    def test_no_native(self):
        self.assertFalse(verify_insertion(self.old,[row(0,2,[],'你快走')],self.b,0,self.spans)[0])
    def test_ambiguous_repeat(self):
        old=row(0,2,[w(0,.7,'好'),w(1.2,2,'走')]);a=[row(0,2,[w(0,.7,'好'),w(.75,1.1,'好'),w(1.2,2,'走')])]
        self.assertEqual(verify_insertion(old,a,a,0,self.spans)[1],'ambiguous_insertion_position')
    def test_low_probability(self):
        a=[row(0,2,[w(0,.7,'你'),w(.75,1.15,'快',.12),w(1.2,2,'走')])]
        self.assertFalse(verify_insertion(self.old,a,a,0,self.spans)[0])
    def test_review_only_no_ctc(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'a.wav'
            with wave.open(str(path),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(64000))
            c=Cue(0,2000,'你走',speaker='A')
            p=dict(start=0,end=2,original='你走',candidate='你快走',reason='contextual_insertion_agreement',native_anchor_status='native_words_unavailable',native_anchors=[])
            report=dict(native_insertion_policy=POLICY,possible_omissions=[p])
            self.assertEqual(recover_omissions([c],path,report,lambda *_:self.fail('CTC called')),[c])
            self.assertEqual(report['possible_omissions'][0]['recovery_status'],'native_anchor_unconfirmed')
    def test_ctc_preserves_geometry(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'a.wav'
            with wave.open(str(path),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(64000))
            c=Cue(0,2000,'你走',speaker='A',x=111,y=122)
            ev,status=verify_insertion(self.old,self.a,self.b,0,self.spans)
            p=dict(start=0,end=2,original='你走',candidate='你快走',reason='contextual_insertion_agreement',native_anchor_status=status,native_anchors=ev)
            report=dict(native_insertion_policy=POLICY,possible_omissions=[p])
            self.assertEqual(recover_omissions([c],path,report,lambda *_:(1,1999)),[Cue(0,2000,'你快走',speaker='A',x=111,y=122)])

if __name__=='__main__':unittest.main()
