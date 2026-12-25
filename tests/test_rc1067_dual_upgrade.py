"""Executable with Python stdlib unittest + project's NumPy dependency."""
import hashlib
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace as S
from threading import Event

import numpy as np
from vnvoice.character_director import Segment
from vnvoice.story_unified import CharacterIndex, UNKNOWN
from vnvoice.story_narrative_resolution import resolve_source_turns
from vnvoice.story_scene_ai import narrative_context, source_context_mask, ContextTooLarge
from vnvoice.story_narrative_v2 import validate, review
from vnvoice.short_gap_asr import short_contexts, project_native_words
from vnvoice.pipeline_recovery import recover_selectively
from vnvoice.inference_director import InferenceDirector
from vnvoice.recognition_report import recognition_diagnostics, completion_text


def story(*parts):
    out=[];p=0
    for text in parts:
        q=text.startswith(('“','"'));kind='dialogue' if q else 'narration'
        out.append(Segment(p,p+len(text),text,kind,UNKNOWN if q else 'Người kể chuyện',
                           'unknown' if q else 'rule','pending' if q else 'confirmed',kind))
        p+=len(text)
    return out


def word(a,b,t,p=.96):return S(start=a,end=b,word=t,probability=p)
def row(a,b,t,words=(),score=-.2):
    return S(start=a,end=b,text=t,avg_logprob=score,no_speech_prob=.08,compression_ratio=1.,words=list(words))


class Narrative(unittest.TestCase):
    def test_source_events(self):
        for suffix,expected in [
            ('\nNghe La Thiên nói vậy, La Lâm sững sờ.','heard-turn'),
            ('\nLa Thiên lời còn chưa nói hết, La Lâm bước tới.','interrupted-turn'),
            (' La Thiên nói ra với giọng lạnh lùng.','post-reported-turn'),
            ('\nLa Thiên liên tiếp nói ra ba chữ "tốt", vẻ mặt rất lạnh.','literal-repeated-turn'),
        ]:
            with self.subTest(suffix=suffix):
                rows=story('“Tốt, tốt, tốt!”',suffix); source=''.join(r.text for r in rows)
                idx=CharacterIndex(rows,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False)
                props=resolve_source_turns(rows,idx,{})
                self.assertEqual(props[0]['rule'],expected)
                self.assertEqual(rows[0].speaker,'La Thiên')
                self.assertEqual(rows[0].review,'suggested')
                for w in props[0]['witnesses']:self.assertEqual(source[w['start']:w['end']],w['quote'])

    def test_source_negatives(self):
        for suffix in [
            '\n\nNghe La Thiên nói vậy, La Lâm sững sờ.',
            '\nNghe La Thiên nói, La Lâm bước tới.',
            '\nLa Thiên ngạc nhiên nói:',
            '\nLa Thiên liên tiếp nói ra hai chữ "tốt", vẻ mặt rất lạnh.',
            '\nLa Thiên nghe thấy La Lâm nói vậy, liền quay đầu.',
            '\nLa Thiên lời còn chưa nói hết câu.',
        ]:
            with self.subTest(suffix=suffix):
                r=story('“Tốt, tốt, tốt!”',suffix);idx=CharacterIndex(r,{'la thiên':'La Thiên'},include_anchors=False)
                self.assertFalse(resolve_source_turns(r,idx,{}))
    def test_manual_and_conflict(self):
        for pre in ('La Lâm nói: ',''):
            r=story(pre,'“Đi thôi!”','\nNghe La Thiên nói vậy, La Lâm sững sờ.')
            if not pre:r[1].speaker='La Lâm';r[1].review='confirmed';r[1].method='manual'
            self.assertFalse(resolve_source_turns(r,CharacterIndex(r,{'la thiên':'La Thiên','la lâm':'La Lâm'},include_anchors=False),{}))
    def test_excerpt_exact_identity_offset(self):
        r=story('Chuyện cũ. '*330+'Cô gái nói: ','“Đi thôi.”')
        ctx=narrative_context(r,1,2,[1],2000)
        self.assertEqual([e['id'] for e in ctx],[0,1])
        e=ctx[0];self.assertGreater(e['source_offset'],0)
        p=dict(context=ctx,targets=[1])
        result={'results':[dict(id=1,speaker='Cô gái',identity_type='description',evidence=[dict(id=0,quote='Cô gái nói:')])]}
        accepted,_=validate(result,p,r,'0123456789012345')
        self.assertTrue(accepted[1][0].endswith(':'+str(r[0].text.index('Cô gái'))+']'))
        e['source_offset']+=1
        self.assertFalse(validate(result,p,r,'0123456789012345')[0])
    def test_partial_quote_not_narration(self):
        r=story('Lưu Ngự đọc câu "La Thiên nói rồi".','“Đi thôi.”')
        t=r[0].text;lo=t.index('La Thiên');hi=t.index('".')
        e=dict(id=0,kind='narration',type='narration',text=t[lo:hi],source_offset=lo,source_end_offset=hi)
        self.assertEqual(source_context_mask(e,r),'\ufffc'*len(e['text']))
        p=dict(context=[e,dict(id=1,kind='dialogue',type='dialogue',text=r[1].text)],targets=[1])
        self.assertFalse(validate({'results':[dict(id=1,speaker='La Thiên',evidence=[dict(id=0,quote=e['text'])])]},p,r,'hash')[0])
    def test_scene_boundary_both_sides(self):
        r=story('“Đi thôi.”','La Thiên đã nói xong.\nChương 2\nMã Thống nói: ','“Không.”')
        left=narrative_context(r,0,1,[0],2000)
        self.assertIn('La Thiên',left[-1]['text']);self.assertNotIn('Mã Thống',left[-1]['text'])
        right=narrative_context(r,1,3,[2],2000)
        self.assertIn('Mã Thống',right[0]['text']);self.assertNotIn('La Thiên',right[0]['text'])
    def test_selected_target_scope(self):
        r=story('La Thiên nói: ','“Đi thôi.”','\nLa Lâm đáp: ','“Được.”')
        calls=[]
        def provider(e,m,p,verify=False):
            calls.append(p['targets'])
            return {'results':[dict(id=i,speaker=None) for i in p['targets']]}
        out,s=review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=provider,selected_target_ids=[3])
        self.assertEqual(calls,[[3],[3]]);self.assertEqual(s['planned_targets'],1);self.assertEqual(out,r)
    def test_budget_priority_retains_every_group(self):
        from vnvoice.story_scene_ai import budgeted_narrative_windows
        r=story('“Một.”','\n','“Hai.”','\n','“Ba.”','\n','“Bốn.”')
        r[0].speaker='La Thiên';r[0].method='rule';r[0].review='suggested'
        groups=[(0,1,[0]),(2,3,[2]),(4,7,[4,6])]
        self.assertEqual(budgeted_narrative_windows(r,groups,2),[groups[2],groups[0],groups[1]])
        self.assertEqual(budgeted_narrative_windows(r,groups,4),[groups[1],groups[2],groups[0]])
        self.assertEqual(budgeted_narrative_windows(r,groups,6),groups)

    def test_budget_resume_all_groups(self):
        r=story('La Thiên nói: ','“Đi thôi.”','\nChương 2\n','“Không.”')
        r[1].speaker='La Thiên';r[1].method='rule';r[1].review='suggested'
        calls=[]
        def provider(e,m,p,verify=False):
            calls.append(p['targets'])
            return {'results':[dict(id=i,speaker=None) for i in p['targets']]}
        with tempfile.TemporaryDirectory() as t:
            opts=dict(endpoint='x',model='x',probe=False,request=provider,budget=2,
                      checkpoint=Path(t)/'ck.db',cache_identity='test')
            out,s=review(''.join(x.text for x in r),r,**opts)
            self.assertEqual(calls,[[3],[3]]);self.assertTrue(s['budget_exhausted'])
            self.assertTrue(s['budget_priority_reordered']);self.assertEqual(s['remaining_targets'],1)
            calls.clear()
            out,s=review(''.join(x.text for x in r),r,**opts)
            self.assertEqual(calls,[[1],[1]])
            self.assertEqual(s['cached_calls'],2);self.assertEqual(s['remaining_targets'],0)

    def test_excerpt_overflow_retries_without_edge(self):
        r=story('Chuyện cũ. '*350+'La Thiên nói: ','“Đi thôi.”')
        calls=[]
        def provider(e,m,p,verify=False):
            calls.append([x['id'] for x in p['context']])
            if len(p['context'])>1:raise ContextTooLarge(9000,4096)
            return {'results':[dict(id=1,speaker=None)]}
        out,s=review(''.join(x.text for x in r),r,endpoint='x',model='x',probe=False,request=provider,context_limit=4096)
        self.assertEqual(calls,[[0,1],[1],[1]]);self.assertEqual(s['completed_targets'],1)


class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/'pcm.wav'
        data=(3000*np.sin(np.arange(12*16000)*.1)).astype('<i2')
        with wave.open(str(self.p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data.tobytes())
    def run_recovery(self,engine,spans,rows=(),**kw):
        return recover_selectively(engine,self.p,list(rows),'vi',12,{'beam_size':3},spans,high_recall=True,adaptive_gaps=True,**kw)
    def test_plan_share_and_bounds(self):
        p=short_contexts([(0,1600),(3200,6400),(8000,11200),(30000,32000),(190000,192000)],192000)
        self.assertNotIn((0,1600),p);self.assertEqual(p[3200,6400],p[8000,11200])
        self.assertTrue(all(0<=a<b<=192000 and b-a<=48000 for a,b in p.values()))
    def test_project_words_not_existing_neighbors(self):
        r=row(.1,1.1,'Trước đi sau',[word(.1,.4,'Trước'),word(.6,.76,' đi'),word(.9,1.1,' sau')])
        p=project_native_words([r],.5,.8);self.assertEqual(len(p),1);self.assertEqual(p[0].text,' đi')
        self.assertAlmostEqual(p[0].start,.1);self.assertAlmostEqual(p[0].end,.26)
        self.assertEqual(r.text,'Trước đi sau')
    def test_project_veto(self):
        for r in [
            row(.1,.8,'Trước đi',[word(.1,.55,'Trước'),word(.6,.8,' đi')]),
            row(.1,.8,'Trước đi',[word(.1,.4,'Trước'),word(.6,.8,' sau')]),
            row(.1,.8,'Trước đi'),
            row(.1,.8,'Trước đi',[word(.1,.4,'Trước'),word(.6,.8,' đi',1.1)]),
            row(.1,.8,'Trước đi',[word(.1,.4,'Trước'),word(.6,.8,' đi',.55)]),
            row(.1,.8,'Trước đi',[word(.1,.4,'Trước'),word(.6,.9,' đi')]),
        ]:self.assertIsNone(project_native_words([r],.5,.8))

    def test_group_reuse_recover_two_cores(self):
        class Engine:
            calls=0
            def transcribe(self,audio,**kw):
                self.calls+=1
                # context origin .4, cores 1.00–1.16 and 1.30–1.50.
                return iter([row(.2,1.3,'X đi nhé Y',[word(.2,.4,'X'),word(.62,.75,' đi'),word(.91,1.08,' nhé'),word(1.15,1.3,' Y')])]),None
        model=Engine()
        old=[row(.5,.9,'X'),row(1.6,1.7,'Y')]
        out,s=self.run_recovery(model,[(16000,18560),(20800,24000)],old)
        self.assertEqual(model.calls,2);self.assertEqual(s['short_context_windows'],1)
        self.assertEqual(s['short_context_recovered'],2)
        self.assertEqual([r.text.strip() for r in out],['X','đi','nhé','Y'])
        self.assertTrue(all(any(x is o for x in out) for o in old))
        self.assertLessEqual(s['decode_calls'],s['call_limit'])
    def test_disagreement_no_insert(self):
        class Engine:
            calls=0
            def transcribe(self,audio,**kw):
                self.calls+=1;t='đi' if self.calls==1 else 'về'
                return iter([row(.61,.75,t,[word(.61,.75,t)])]),None
        out,s=self.run_recovery(Engine(),[(16000,18560)])
        self.assertFalse(out);self.assertEqual(s['short_context_deferred'],1)
        self.assertEqual(s['unresolved'][0]['reason'],'short_context_unconfirmed')
    def test_partial_core_residual_is_not_declared_complete(self):
        class Engine:
            def transcribe(self,audio,**kw):
                return iter([row(.65,.78,'đi',[word(.65,.78,'đi')])]),None
        pending=[];out,s=self.run_recovery(Engine(),[(16000,24800)],pending=pending)
        self.assertEqual(len(out),1)
        self.assertTrue(any(x['reason']=='short_context_partial_coverage' for x in s['unresolved']))
        self.assertTrue(pending)
        self.assertTrue(s['short_context_residual_vad'])
    def test_budget_handoff(self):
        class Engine:
            def transcribe(self,audio,**kw):raise AssertionError('budget')
        inf=InferenceDirector(12,high_recall=True);inf.report['call_limit']=0
        pending=[];out,r=self.run_recovery(Engine(),[(16000,18560)],inference=inf,pending=pending)
        self.assertFalse(out);self.assertEqual(pending,[(1.,1.16,[])])
        self.assertEqual(r['decode_calls'],0)
        d=recognition_diagnostics({'recall_audit':r})
        self.assertIn('Còn vùng chưa xác minh',completion_text(0,0,d))
    def test_normal_mode_preserved(self):
        class Engine:
            def transcribe(self,audio,**kw):raise AssertionError('unexpected call')
        out,r=recover_selectively(Engine(),self.p,[],'vi',12,{'beam_size':3},[(16000,18560)])
        self.assertFalse(out);self.assertEqual(r['deferred_short_vad'],[dict(start=1.,end=1.16)])
    def test_cancel(self):
        stop=Event();stop.set()
        with self.assertRaises(InterruptedError):self.run_recovery(None,[(16000,18560)],cancel=stop)
    def test_benchmark_route_exposes_rescan(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        from io import StringIO
        from vnvoice import recognition_acceptance as tool
        with patch.object(tool,'evaluate_run',return_value={}) as run,redirect_stdout(StringIO()):
            self.assertEqual(tool.main(['run','a.mp4','a.srt','out','--recall','--rescan-gaps']),0)
            self.assertTrue(run.call_args.args[3]['rescan_gaps'])
            self.assertEqual(run.call_args.args[3]['audio_enhancement'],'recall_auto')
    def test_silence_not_recovered(self):
        with wave.open(str(self.p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x00'*12*32000)
        out,r=self.run_recovery(None,[(16000,18560)])
        self.assertFalse(out);self.assertEqual(r['decode_calls'],0)
        self.assertEqual(len(r['digital_silence_skipped']),1)


if __name__=='__main__':unittest.main()
