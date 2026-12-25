import unittest
from unittest.mock import Mock
from types import SimpleNamespace as S
from vnvoice.multi_evidence_recognition import boundary_vote, resolve_review, weak_core_word
from vnvoice.subtitle_deep_review import listening_rows
from vnvoice.video_tools import Cue
from test_rc1086_multi_evidence import FIX, run_worker


class ReviewBoundaries(unittest.TestCase):
    def test_word_collision_never_supplies_new_text(self):
        word=S(start=.2,end=.75,word='Chào',probability=.91)
        row=S(start=.2,end=.75,text='Chào',words=[word])
        vote=boundary_vote([row],500,950)
        self.assertEqual(vote,'Chào')
        self.assertEqual(resolve_review('Chào','','chào.',boundary=vote),('Chào','boundary_agreement'))
        for original,other in [('Sai','Chào'),('Sai','Sai'),('Chào',''),('Chào','khác')]:
            self.assertEqual(resolve_review(original,'',other,boundary=vote)[0],'')
        row.words.insert(0,S(start=.1,end=.2,word='x ',probability=.95))
        row.text='x Chào'
        self.assertEqual(boundary_vote([row],500,950),'')
    def test_weak_word_blocks_even_agreement(self):
        row=S(words=[S(start=.5,end=.87,probability=.23)])
        self.assertTrue(weak_core_word([row],500,900))
        self.assertFalse(weak_core_word([row],900,1000))
        self.assertEqual(resolve_review('xin','xin','xin',weak=True),('','unresolved_weak_word'))
        self.assertEqual(resolve_review('xin','xin','xin chào')[0],'')
    def test_repeat_resets_decision_counters(self):
        _,calls,s=run_worker(FIX,[(0,500,960)],{0:'Wait there.'},['Wait here.','Wait here.'],cache=True,repeat=True)
        self.assertEqual((len(calls),s['confirmation_windows'],s['candidate_agreement'],s['cached'],s['inferred']),(2,1,1,2,0))
    def test_listen_only_excludes_protected(self):
        cues=[Cue(i*1000,i*1000+900,'Chào') for i in range(3)]
        cues[2].karaoke=True
        rows=list(listening_rows(cues,dict.fromkeys(range(3),'unresolved_boundary'),{1}))
        self.assertEqual([r.kind for r in rows],['listen'])
    def test_no_false_complete(self):
        from test_rc1086_workflow_publication import method
        from vnvoice.workflow_outcome import receipt
        fn=method('_task_done')
        for result in (object(),receipt('render','completed','pending',total=1,done=1)):
            ui=Mock()
            ui._active_task_name='other'
            fn(ui,result,lambda _:None)
            self.assertNotEqual(ui.progress_bar.setValue.call_args.args[0],100)
            self.assertIn(ui._active_task_ticket.publish.call_args.args[0],('needs_review','incomplete'))
            ui._task_failed.assert_not_called()
    def test_strong_average_hides_one_weak_word(self):
        from vnvoice.multi_evidence_recognition import lexical_risk
        r=S(start=0,end=1,text='move now',avg_logprob=-.2,
            words=[S(start=0,end=.4,word='move',probability=.95),
                   S(start=.4,end=.9,word=' now',probability=.25)])
        self.assertTrue(lexical_risk(r,'en'))
        r.words[0].probability=.55
        self.assertFalse(lexical_risk(r,'en'))
    def test_only_zero_padding_can_support_a_proposal(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import wave
        from vnvoice.multi_evidence_recognition import silent_padding_consensus
        def rows(start,probability=.9):
            w=S(start=start,end=.8,probability=probability,word='Hello')
            return [S(start=start,end=.8,text='Hello',words=[w])]
        with TemporaryDirectory() as d:
            p=Path(d)/'test.wav'
            for sample in (0,1):
                with wave.open(str(p),'wb') as f:
                    f.setparams((1,2,16000,0,'NONE',''))
                    f.writeframes(bytes([sample,0])+bytes(7998)+b'\1\0'*9600+bytes(4800))
                def allowed(first,second):
                    return silent_padding_consensus(p,first,second,(0,1000),(250,850),'Hello')
                self.assertEqual(allowed(rows(.1),rows(.25)),not sample)
                self.assertFalse(allowed(rows(.1,.2),rows(.25)))
                self.assertFalse(allowed(rows(.1),[]))
    def test_retry_only_for_same_source_and_original(self):
        from vnvoice.review_alternatives import alternatives,bind,lookup
        row=dict(start=1.722,end=2.722,original=' We need to move up.',candidate=' We need to move now.',reason='single_retry_unconfirmed')
        cues=[Cue(1800,2784,'We need to move up.')]
        audit=lambda *items:{'recall_audit':{'uncertain_existing':items}}
        hints=alternatives(cues,audit(row))
        self.assertEqual(hints,{0:'We need to move now.'})
        record=bind('id',cues,hints)
        self.assertEqual(lookup(record,'id',cues),hints)
        self.assertFalse(lookup(record,'changed',cues))
        self.assertFalse(alternatives(cues,audit(row,dict(row,candidate='another'))))
        self.assertFalse(alternatives(cues+[Cue(2000,2100,'overlap')],audit(row)))
        self.assertFalse(alternatives(cues,audit(dict(row,candidate='<b>bad</b>'))))
        listening=list(listening_rows(cues,{0:'unresolved_weak_word'},set(),hints))
        self.assertEqual(listening[0].kind,'listen')
        self.assertIn('move now',listening[0].after)
        cues[0].text='edited'
        self.assertFalse(lookup(record,'id',cues))
        self.assertFalse(alternatives(cues,audit(row)))
