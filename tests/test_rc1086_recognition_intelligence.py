"""Real PCM and scripted inference: validate routing, not speech-model quality."""
import unittest
import wave
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as S
from unittest.mock import patch
from vnvoice.video_tools import Cue
from vnvoice.completion_guidance import attach_guidance
from vnvoice.subtitle_deep_review import plan_evidence_review, publication_receipt
from vnvoice.multi_evidence_recognition import cue_priorities, supported_core_text
from vnvoice.workflow_outcome import workflow_outcome, display_progress

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.cues=[Cue(i*2000,i*2000+1000,'ordinary sentence') for i in range(4)]
        self.spans=[(c.start_ms,c.end_ms) for c in self.cues]
        self.stamp=dict(schema=1,signature=[1],mode='adaptive',duration_ms=8000,spans_ms=self.spans)
    def plan(self, stamp=None, spans=None):
        return plan_evidence_review(self.cues,self.spans if spans is None else spans,8000,(),(),self.stamp if stamp is None else stamp,'en')
    def test_typed_routing_and_staleness(self):
        windows=[[a*16,b*16] for a,b in self.spans]
        typed=[dict(start_sample=a,end_sample=b,reasons=[reason]) for (a,b),reason in zip(windows,['residual_pcm_conflict','timing_tail','residual_checkpoint'])]
        stamp=attach_guidance(self.stamp,self.cues,dict(recommended_action='review_original_audio',reason_codes=['lexical_review'],review_targets=dict(regions_samples=windows,typed_regions=typed)))
        plan=self.plan(stamp)
        self.assertEqual(plan['routed'],{0:'acoustic_conflict',1:'timing_conflict'})
        self.assertEqual(plan['timing'],[1])
        self.assertEqual([r[0] for r in plan['regions']],[2,3])
        priorities=cue_priorities(self.cues,stamp,'en')
        self.assertIn('ASR trước đó còn nghi vấn',priorities[3][1])
        for i in range(3): self.assertNotIn('ASR trước đó còn nghi vấn',priorities.get(i,(0,()))[1])
        self.cues[0].text='edited sentence'
        self.assertEqual(self.plan(stamp)['routed'],{})
    def test_scope_and_manual_selection(self):
        spans=self.spans[1:]
        self.assertEqual(self.plan(spans=spans)['routed'],{0:'low_vad_support'})
        self.assertEqual(self.plan(dict(self.stamp,evidence_scope='partial'),spans)['routed'],{})
        self.assertEqual(self.plan(spans=[])['routed'],{})
        from vnvoice.review_session import plan_session
        p=plan_session(self.cues,spans,8000,(),{},[0],confirmation=True)
        self.assertEqual([r[0] for r in p['regions']],[0])
    def test_gate_does_not_certify_routed(self):
        from vnvoice.subtitle_quality_gate import evaluate
        plan=self.plan(spans=self.spans[1:])
        gate=evaluate(dict(gaps=[],total_ms=3000),plan,{i:'match' for i in range(4)},dict(error_count=0,warning_count=0),dict(unchanged=4),[],dict(total=4),4,4)
        self.assertFalse(gate['ready'])
        self.assertIn('residual',[k for k,_ in gate['issues']])

class PcmTests(unittest.TestCase):
    def test_single_read_and_truncated_rejected(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'audio.wav'
            with wave.open(str(path),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''))
                f.writeframes(b'\x01\x00'*16000)
            words=[S(start=i/100,end=(i+1)/100,word='word ',probability=.9) for i in range(100)]
            row=S(start=0,end=1,text=' '.join(['word']*100),words=words)
            with patch.object(wave.Wave_read,'readframes',autospec=True,side_effect=wave.Wave_read.readframes) as read:
                self.assertEqual(supported_core_text(path,[row],0,1000),row.text)
                self.assertEqual(read.call_count,1)
            path.write_bytes(path.read_bytes()[:-10])
            self.assertEqual(supported_core_text(path,[row],0,1000),'')

class StrictWorkerTests(unittest.TestCase):
    def test_legacy_cache_cannot_downgrade_strict_words(self):
        from vnvoice import region_asr, model_manager, decoded_audio_cache
        source=Path(__file__).parent/'media/rc52/narration.wav'
        calls=[]
        with TemporaryDirectory() as tmp:
            model=Path(tmp)/'model';model.mkdir();(model/'config.json').write_text('{}')
            def decode(audio,**kw):
                calls.append(kw['beam_size'])
                row=S(start=.01,end=.4,text='Wait there.',words=[S(start=.02,end=.2,word='unrelated',probability=.9)],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)
                return iter([row]),S(language='en')
            with patch.object(model_manager,'inspect_model',return_value=dict(ready=True,path=str(model))),patch.object(decoded_audio_cache,'prepare_audio',side_effect=lambda src,dst,**kw:shutil.copyfile(src,dst)),patch.object(region_asr._LazyRegionModel,'transcribe',side_effect=decode):
                run=region_asr.recognize_cue_regions.__wrapped__
                args=(source,[(0,500,960)],'en','small',5,'',Path(tmp)/'cache')
                old=run(*args,skip_exact_silence=True)
                self.assertEqual(old,[(0,'Wait there.')])
                stats={}
                new=run(*args,skip_exact_silence=True,original_texts={0:'Wait here.'},review_stats=stats)
                self.assertEqual(new,[(0,'')])
                self.assertEqual(stats['invalid_views'],2)
                self.assertEqual(len(calls),3)
                again=run(*args,skip_exact_silence=True,original_texts={0:'Wait here.'})
                self.assertEqual(again,[(0,'')])
                self.assertEqual(len(calls),5)

class ReceiptTests(unittest.TestCase):
    def test_all_dispositions(self):
        regions=[(0,0,1000),(1,2000,3000)]
        for evidence,kwargs,state,disposition in [
            ({},dict(stale=True),'incomplete','not_applied'),
            ({0:'match'},dict(),'incomplete','not_applied'),
            ({0:'match',1:'change'},dict(),'needs_review','not_applied'),
            ({0:'match',1:'unknown'},dict(accepted=True),'incomplete','reported'),
            ({0:'match',1:'match'},dict(accepted=True),'needs_review','reported'),
            ({0:'match',1:'change'},dict(mixed=True),'needs_review','reported')]:
            r=workflow_outcome(publication_receipt(regions,evidence,**kwargs))
            self.assertEqual((r['outcome'],r['disposition']),(state,disposition))
            self.assertLess(display_progress(r),100)
    def test_gui_callbacks_publish_before_continuation(self):
        import ast
        root=Path(__file__).parents[1]
        tree=ast.parse((root/'src/vnvoice/main.py').read_text())
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_deep_content_review')
        done=next(n for n in node.body[-1].body if isinstance(n,ast.FunctionDef) and n.name=='done') if isinstance(node.body[-1],ast.Try) else None
        self.assertIsNotNone(done)
        self.assertEqual(ast.unparse(done.body[0]),'return review_result(results)')
        self.assertTrue(any(isinstance(n,ast.Assign) and ast.unparse(n)=='self._subtitle_completion_pending = on_complete' for n in ast.walk(node)))

if __name__=='__main__':unittest.main()
