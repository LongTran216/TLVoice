import unittest, wave, tempfile, shutil
from pathlib import Path
from threading import Event
from types import SimpleNamespace as S
from unittest.mock import patch
from contextlib import ExitStack
from vnvoice.review_session import partition,plan_session
from vnvoice.video_tools import Cue
from vnvoice import region_asr


class Session(unittest.TestCase):
    def test_point(self):
        from vnvoice.review_session import occupied_row
        c=[Cue(0,1000,'A'),Cue(1000,2000,'B'),Cue(2000,3000,'Phụ đề mới')]
        self.assertEqual(occupied_row(c,999,4000),0)
        self.assertEqual(occupied_row(c,1000,4000),1)
        self.assertIsNone(occupied_row(c,2000,4000))
        self.assertIsNone(occupied_row(c,3500,4000))
        c[2].speaker='A'
        self.assertEqual(occupied_row(c,2000,4000),2)
        c[1].start_ms=500
        with self.assertRaises(ValueError):occupied_row(c,700,4000)

    def test_plan(self):
        cues=[Cue(i*2000,i*2000+1800,'xin') for i in range(80)]
        plan=plan_session(cues,[],160000,{2},{0:'match',1:'addition'},list(range(70))*2)
        self.assertEqual([i for i,_,_ in plan['regions']],[1]+list(range(3,70)))
        self.assertEqual(plan['groups'],[(0,32),(32,64),(64,68)])
        self.assertEqual((plan['matched'],plan['excluded']),(1,1))

    def test_time_limit(self):
        self.assertEqual(partition([(i*25000,(i+1)*25000) for i in range(9)]),[(0,4),(4,8),(8,9)])

    def test_overlap_unselected(self):
        c=[Cue(0,2000,'a'),Cue(1500,3000,'b')]
        self.assertFalse(plan_session(c,[],3000,[],{},[0])['regions'])
        with self.assertRaises(ValueError): plan_session(c,[],3000,[],{},[-1])

    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.source=self.root/'source.wav'
        self.model=self.root/'model'
        self.model.mkdir()
        (self.model/'config.json').write_text('{}')
        self.calls=0
        self.prepare=0
        def prepare(src,dst,**kw):
            self.prepare+=1
            shutil.copyfile(src,dst)
        def transcribe(x,**kw):
            self.calls+=1
            return iter([S(start=.1,end=.8,text='hello',words=[S(start=.1,end=.8,word='hello',probability=.9)],avg_logprob=-.2,no_speech_prob=.1)]),S(language=kw['language'])
        stack.enter_context(patch('vnvoice.model_manager.inspect_model',return_value=dict(ready=True,path=str(self.model))))
        stack.enter_context(patch('vnvoice.decoded_audio_cache.prepare_audio',prepare))
        stack.enter_context(patch.object(region_asr._LazyRegionModel,'transcribe',staticmethod(transcribe)))
        self.rows=[(i,1000*i,1000*(i+1)) for i in range(70)]
        with wave.open(str(self.source),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            f.writeframes(b'\x00\x10'*16000*69 + bytes(32000))
    def execute(self,**kw):
        self.stats={}
        return region_asr.recognize_cue_regions.__wrapped__(self.source,self.rows,'en','small',
             checkpoint_dir=self.root/'cache',skip_exact_silence=True,review_stats=self.stats,
             context_bounds={i:(a,b) for i,a,b in self.rows},**kw)

    def test_replay(self):
        events=[]
        initial=self.execute(progress=lambda n,total,label:events.append(n))
        self.assertEqual(initial,[(i,'hello') for i in range(69)]+[(69,'')])
        self.assertEqual(events,list(range(1,71)))
        self.assertEqual((self.calls,self.prepare),(69,1))
        self.assertEqual(self.stats,dict(groups=3,inferred=69,silent=1,cached=0))
        self.assertEqual(initial,self.execute())
        self.assertEqual(self.stats,dict(groups=3,inferred=0,silent=1,cached=69))
        self.assertEqual(self.calls,69)
        self.execute(glossary='hello')
        self.assertEqual(self.calls,138)

    def test_stop_resume(self):
        event=Event()
        with self.assertRaises(InterruptedError):
            self.execute(cancel=event,progress=lambda n,*_:event.set() if n==32 else None)
        self.assertEqual(self.calls,32)
        self.assertEqual(len(self.execute()),70)
        self.assertEqual((self.stats['cached'],self.stats['inferred']),(32,37))
        self.assertEqual(self.calls,69)

    def test_changed_source(self):
        def change(n,*_):
            if n==32:self.source.write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError,'Nguồn'):self.execute(progress=change)
        self.assertEqual(self.calls,32)

    def test_incomplete(self):
        with patch.object(region_asr,'transcribe',return_value=([], 'en')):
            with self.assertRaisesRegex(RuntimeError,'Thiếu kết quả'):self.execute()


class Route(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ast
        src=Path(__file__).resolve().parents[1]/'src/vnvoice/main.py'
        tree=ast.parse(src.read_text(encoding='utf-8')+'\n'+src.with_name('video_recovery_controller.py').read_text(encoding='utf-8'))
        names={'_video_recognize_at_point','_video_recognize_region','_video_deep_content_review'}
        nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name in names]
        cls.env=dict(__package__='vnvoice',__name__='vnvoice.main',Path=Path)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(src),'exec'),cls.env)

    def setUp(self):
        from unittest.mock import Mock
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        src=root/'source.mp4'
        src.write_bytes(b'abc')
        self.box=Mock(Yes=1)
        self.box.question.return_value=1
        self.env.update(QMessageBox=self.box,PROJECT_DIR=root)
        cues=[Cue(i*1000,i*1000+1000,'xin') for i in range(70)]
        self.ui=S(video_source=S(text=lambda:str(src)),_video_collect_cues=lambda:cues,
          pro_timeline=S(canvas=S(locked=False)),_queue_active=False,queue=[],
          _video_locked_speaker_rows=Mock(return_value=set()),_video_project_duration=lambda:70000,
          _video_recovery_context=lambda:(str(src),('source',),'state',cues),
          video_asr_model=S(currentData=lambda:'small'),video_source_lang=S(text=lambda:'vi'),
          video_asr_beam=S(value=lambda:5),video_asr_glossary=S(text=lambda:''),video_asr_resume=S(isChecked=lambda:False),
          _subtitle_table_state=lambda:'state',_video_deep_review_key=Mock(return_value='key'),
          _video_recovery_current=Mock(return_value=True),_video_recognize_regions_done=Mock(return_value=True),
          enqueue=Mock(),video_status=Mock(),_recognition_content=lambda:'dialogue')
        self.ui.video_status.text.return_value='done'
        self.ui._video_recognize_region=lambda **opts:self.env['_video_recognize_region'](self.ui,**opts)

    def test_point_route(self):
        self.env['_video_recognize_at_point'](self.ui,1750)
        self.box.warning.assert_not_called()
        self.assertEqual(self.ui.enqueue.call_args.args[2],[(1,1000,2000)])
        self.ui._video_locked_speaker_rows.return_value={1}
        self.env['_video_recognize_at_point'](self.ui,1750)
        self.ui.enqueue.assert_called_once()

    def test_selected_route(self):
        self.env['_video_deep_content_review'](self.ui,selected_ids=set(range(70)))
        self.box.warning.assert_not_called()
        self.ui.enqueue.assert_called_once()
        self.assertEqual(len(self.ui.enqueue.call_args.args[2]),70)
        opts=self.ui.enqueue.call_args.kwargs
        opts['review_stats'].update(groups=3,inferred=70,cached=0,silent=0)
        answer=[(i,'xin') for i in range(70)]
        opts['success'](answer[:-1])
        self.ui._video_recognize_regions_done.assert_not_called()
        self.ui._video_locked_speaker_rows.return_value={2}
        opts['success'](answer)
        self.ui._video_recognize_regions_done.assert_not_called()
        self.ui._video_locked_speaker_rows.return_value=set()
        opts['success'](answer)
        self.ui._video_recognize_regions_done.assert_called_once()


if __name__=='__main__':
    unittest.main(verbosity=2)
