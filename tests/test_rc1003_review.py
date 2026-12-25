import unittest
import tempfile
import subprocess
import shutil
from pathlib import Path
from random import Random
from threading import Event
from dataclasses import replace
from vnvoice.character_director import parse_story, story_evidence
from vnvoice.video_tools import Cue
from vnvoice.cue_risk import review_rows, review_batch, nearby_duplicates
from vnvoice.character_memory import regions
from vnvoice.shared_alignment_evidence import evidence_for_cues
from vnvoice.pre_dub_timing import preflight
from vnvoice.subtitle_benchmark import compare
from vnvoice.translation_quality import audit_translation
from vnvoice.timeline_math import group_drag_delta, group_envelope
from vnvoice.video_mixer import verify_mixed_tracks, render_mixed_video
from vnvoice.task_runtime import TaskCancelled


class Review(unittest.TestCase):
    def test_repeated(self):
        ref=[Cue(0,1000,'Vâng'),Cue(1000,2000,'Vâng')]
        pred=[Cue(0,1800,'Vâng'),Cue(1800,2000,'Vâng')]
        b=compare(ref,pred)['boundaries']
        self.assertEqual((b['matched'],b['repeated']['matched'],b['repeated']['max_error_ms']),(0,2,800))
        self.assertIsNone(compare(ref,pred[:1])['boundaries']['repeated']['max_error_ms'])
        pred[1].start_ms=900
        self.assertEqual(compare(ref,pred)['boundaries']['repeated']['matched'],0)

    def test_placeholder(self):
        cues=[Cue(0,2000,'Phụ đề mới',speaker='A')]
        self.assertEqual(review_rows(cues,[],{},[],{}, {0})[0][1::2],('Dòng tạm',True))
        self.assertTrue(preflight(cues,'')['warnings'])
        self.assertFalse(review_batch(cues,[],2000,{0},{},{0})['regions'])

    def test_interior(self):
        cues=[Cue(0,2000,'Xin chào')]
        groups={}
        words=[Cue(0,500,'Xin'),Cue(1500,2000,'chào')]
        self.assertEqual(evidence_for_cues(words,cues,by_row=groups),(words,1))
        self.assertEqual(review_rows(cues,[(0,2000)],groups,[],{},set())[0][1],'Giữa hai từ')
        self.assertFalse(review_rows(cues,[(0,500),(1500,2000)],groups,[],{},set()))
        self.assertEqual(evidence_for_cues(words,[Cue(0,2000,'sai')]),([],0))

    def test_sparse(self):
        self.assertEqual(review_rows([Cue(0,2000,'Xin')],[(0,2000)],{},[],{},set())[0][1],'Ít chữ')

    def test_budget(self):
        cues=[Cue(i*2000,i*2000+1800,'xin') for i in range(80)]
        result=review_batch(cues,[],160000,{0},{1:'match'},range(70))
        self.assertEqual(len(result['regions']),32)
        self.assertLessEqual(result['decode_seconds'],120)
        self.assertTrue(all(2<=i<70 for i,_,_ in result['regions']))
        cues[2].start_ms=3500
        self.assertFalse(review_batch(cues,[],160000,set(),{},[2])['regions'])

    def test_duplicates(self):
        c=[Cue(0,1000,'Tôi đang về'),Cue(1200,2000,'Tôi đang về')]
        self.assertEqual(nearby_duplicates(c),[(0,1)])
        self.assertTrue(preflight(c,'')['warnings'])
        c[1].speaker='Nam'
        self.assertFalse(nearby_duplicates(c))

    def test_translation(self):
        c=[Cue(0,1000,'Hello there'),Cue(1200,2000,'Different')]
        d=[replace(x,text='Tôi đang về') for x in c]
        self.assertTrue(audit_translation(c,d,'en','vi',duration_aware=True))
        self.assertFalse(audit_translation(c,d,'en','vi'))

    def parse(self,text):
        rows=parse_story(text,known_names=['Lâm Phong','Tô Vân'])
        self.assertEqual(''.join(x.text for x in rows),text)
        return [x for x in rows if x.kind=='dialogue']

    def test_speaker(self):
        for text in ['Lâm Phong nói: “Tô Vân, đợi đã!” “Ta còn một việc.”',
                     'Lâm Phong nói: “Ta đã gặp Tô Vân.” “Nàng vẫn khỏe.”']:
            rows=self.parse(text)
            self.assertEqual([x.speaker for x in rows],['Lâm Phong']*2)
            self.assertEqual(story_evidence(rows[1])[0],'Tiếp lời')
            self.assertEqual(rows[1].review,'suggested')

    def test_reply(self):
        rows=self.parse('“Đừng đi!” Lâm Phong nói. “Ta ở lại.” Tô Vân đáp.')
        self.assertEqual([x.speaker for x in rows],['Lâm Phong','Tô Vân'])

    def test_barriers(self):
        for text in ['Lâm Phong hỏi: “Ai?” “Ta đây.”','Lâm Phong nói: “Đi.”\n“Đứng lại.”',
                     'Lâm Phong nói: “Đi.” *** “Đứng lại.”']:
            self.assertNotEqual(self.parse(text)[-1].method,'context-quote-run')

    def test_regions(self):
        import numpy as np
        rng=Random(42)
        for k in range(500):
            t=0
            cues=[]
            for _ in range(rng.randrange(1,80)):
                d=rng.randrange(500,6000)
                cues.append(Cue(t,t+d,'abc',speaker=rng.choice('AB')))
                t+=d+rng.randrange(-900 if k%3==0 else 0,200)
            if k%7==0: rng.shuffle(cues)
            allowed=None if k%2 else set(range(0,80,2))
            candidates=[]
            for i,c in sorted(enumerate(cues), key=lambda item:(item[1].start_ms,item[0])):
                if c.speaker!='A' or (allowed is not None and i not in allowed) or c.end_ms-c.start_ms<1800: continue
                if any(j!=i and d.start_ms<c.end_ms and d.end_ms>c.start_ms for j,d in enumerate(cues)): continue
                a,b=c.start_ms+100,c.end_ms-100
                if a<0: continue
                n=min(3000,b-a); a+=(b-a-n)//2
                if all(a>=q or a+n<=p for p,q in candidates): candidates.append((a,a+n))
            if len(candidates)>6: candidates=[candidates[i] for i in np.linspace(0,len(candidates)-1,6).astype(int)]
            self.assertEqual(regions(cues,'A',allowed),candidates)

    def test_drag(self):
        rng=Random(42)
        for _ in range(500):
            intervals=[(rng.randrange(100,400),rng.randrange(500,900)) for _ in range(rng.randrange(1,80))]
            args=(intervals[0][0],rng.randrange(-2000,2000),1000,rng.choice([0,100]))
            self.assertEqual(group_drag_delta(intervals,*args),group_drag_delta(group_envelope(intervals),*args))

    def test_cancel(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'out.mp4';out.write_bytes(b'old')
            e=Event();e.set()
            with self.assertRaises(TaskCancelled):
                render_mixed_video(Path(tmp)/'a.mp4',out,narration=Path(tmp)/'b.wav',stop_event=e)
            self.assertEqual(out.read_bytes(),b'old')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_track_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.mp4'
            for d in [1,2]:
                subprocess.run(['ffmpeg','-y','-v','error','-f','lavfi','-i','color=s=160x120:r=25:d=2','-f','lavfi','-i',f'sine=frequency=220:duration={d}','-c:v','libx264','-c:a','aac',str(p)],check=True)
                if d==1:
                    with self.assertRaises(RuntimeError):verify_mixed_tracks(p)
                else:self.assertLessEqual(verify_mixed_tracks(p),250)


if __name__=='__main__':
    unittest.main(verbosity=2)
