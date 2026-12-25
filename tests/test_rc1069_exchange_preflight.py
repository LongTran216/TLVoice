"""RC1069: graph evidence and one-view admission; no model downloads."""
import unittest
from test_rc1068_dual_evidence import story,idx,w,row
from vnvoice.story_exchange_graph import resolve_exchanges
from vnvoice.omission_evidence import native_preflight,verify_insertion
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex

def set_anchor(r,i,name):
    r[i].speaker=name;r[i].method='context-source-owner';r[i].review='suggested'

def resolve(r):
    return resolve_exchanges(r,idx(r))

class Exchange(unittest.TestCase):
    def test_interrupted_chain(self):
        r=story('La Lâm nói: ','“Ta muốn hỏi...”','\nChưa đợi La Lâm nói xong, La Thiên trầm giọng nói: ','“Ta vẫn là thiếu gia hay không?”','\n','“Đương nhiên!”','\n','“Vậy lời ta nói ngươi có nghe không?”','\n','“Nghe!”','\n','“Cho ta uống đan dược vào ngay.”',' La Thiên nói bằng giọng ra lệnh.')
        for i,n in [(1,'La Lâm'),(3,'La Thiên'),(11,'La Thiên')]:set_anchor(r,i,n)
        p=resolve(r)
        self.assertEqual({k:v['actor'] for k,v in p.items()},{5:'La Lâm',7:'La Thiên',9:'La Lâm'})
        src=''.join(x.text for x in r)
        self.assertTrue(all(src[witness['start']:witness['end']]==witness['quote'] for x in p.values() for witness in x['witnesses']))
    def test_no_alternation(self):
        r=story('La Thiên hỏi: ','“Có chuyện gì?”','\n','“Ta không biết.”','\n','“Ta còn có việc.”',' La Lâm nói.')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        self.assertFalse(resolve(r))
    def test_literal_answer(self):
        r=story('La Thiên hỏi: ','“Có chuyện gì vui?”','\n','“Chuyện tốt.”','\n','“Chuyện tốt, ha ha ha...”',' La Lâm nói.')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        self.assertEqual(resolve(r)[3]['actor'],'La Lâm')
    def test_boundary(self):
        r=story('La Thiên hỏi: ','“Có chuyện gì vui?”','\n\n','“Chuyện tốt.”','\n','“Chuyện tốt, ha ha ha...”',' La Lâm nói.')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        self.assertFalse(resolve(r))
    def test_source_anchor_required(self):
        r=story('La Thiên hỏi: ','“Có chuyện gì vui?”','\n','“Chuyện tốt.”','\n','“Chuyện tốt, ha ha ha...”',' La Lâm ngồi xuống.')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        self.assertFalse(resolve(r))
    def test_action_execution(self):
        r=story('La Thiên nói: ','“Mau đưa con báo vào sân.”','\n','“Tuân lệnh!”','\nLa Lâm ôm con báo chạy ra sân.')
        set_anchor(r,1,'La Thiên')
        self.assertEqual(resolve(r)[3]['actor'],'La Lâm')
    def test_bad_action_object(self):
        r=story('La Thiên nói: ','“Mau đưa con báo vào sân.”','\n','“Tuân lệnh!”','\nLa Lâm cầm cuốn sách.')
        set_anchor(r,1,'La Thiên');self.assertFalse(resolve(r))
    def test_reply_followup(self):
        r=story('La Thiên nói: ','“Ta đi đây.”','\n','“À!”',' La Lâm khẽ lên tiếng, lại hỏi: ','“Khi nào trở lại?”')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        self.assertEqual(resolve(r)[3]['actor'],'La Lâm')
    def test_laughter_reference(self):
        r=story('','“Ha ha ha...”','\n','“Thật vui!”',' La Lâm điên cuồng cười lớn. Tiếng cười này khiến người ta giật mình.')
        set_anchor(r,3,'La Lâm');self.assertEqual(resolve(r)[1]['actor'],'La Lâm')
    def test_adjacent_laughter_not_enough(self):
        r=story('','“Ha ha ha...”','\n','“Thật vui!”',' La Lâm bước đi.')
        set_anchor(r,3,'La Lâm');self.assertFalse(resolve(r))
    def test_preserve_manual(self):
        r=story('La Thiên hỏi: ','“Có chuyện gì vui?”','\n','“Chuyện tốt.”','\n','“Chuyện tốt, ha ha ha...”',' La Lâm nói.')
        set_anchor(r,1,'La Thiên');set_anchor(r,5,'La Lâm')
        r[3].speaker='La Thiên';r[3].review='confirmed';r[3].method='manual'
        self.assertFalse(resolve(r));self.assertEqual(r[3].speaker,'La Thiên')

class Preflight(unittest.TestCase):
    def setUp(self):
        self.old=row(0,2,[w(0,.7,'你'),w(1.2,2,'走')]);self.spans=[(0,32000)]
        self.good=[row(0,2,[w(0,.7,'你'),w(.75,1.15,'快'),w(1.2,2,'走')])]
    def test_pass_not_confirmation(self):
        ok,status=native_preflight(self.old,self.good,0,self.spans)
        self.assertTrue(ok);self.assertEqual(status,'eligible_second_view')
    def test_no_timestamp(self):
        a=[row(0,2,[],'你快走')]
        self.assertEqual(native_preflight(self.old,a,0,self.spans),(False,'native_words_unavailable'))
    def test_displaced(self):
        a=[row(0,2,[w(0,.3,'你'),w(.3,.65,'快'),w(1.2,2,'走')])]
        self.assertFalse(native_preflight(self.old,a,0,self.spans)[0])
    def test_low_insert_probability(self):
        a=[row(0,2,[w(0,.7,'你'),w(.75,1.15,'快',.12),w(1.2,2,'走')])]
        self.assertFalse(native_preflight(self.old,a,0,self.spans)[0])
    def test_vad(self):
        self.assertFalse(native_preflight(self.old,self.good,0,[(0,11200),(19200,32000)])[0])
    def test_unique_mapping(self):
        old=row(0,2,[w(0,.7,'好'),w(1.2,2,'走')]);a=[row(0,2,[w(0,.7,'好'),w(.75,1.15,'好'),w(1.2,2,'走')])]
        self.assertEqual(native_preflight(old,a,0,self.spans),(False,'ambiguous_insertion_position'))
    def test_no_bypass_on_disagreement(self):
        other=[row(0,2,[w(0,.7,'你'),w(.75,1.15,'慢'),w(1.2,2,'走')])]
        self.assertTrue(native_preflight(self.old,self.good,0,self.spans)[0])
        self.assertFalse(verify_insertion(self.old,self.good,other,0,self.spans)[0])

if __name__=='__main__':unittest.main()
