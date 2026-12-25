import unittest,json,tempfile,os
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
from vnvoice.visual_speaker_fusion import fuse
from vnvoice.visual_speaker_workspace import rebind_evidence
from vnvoice.character_director import (parse_story,refresh_quote_runs,retain_confirmed,
     confirmed_assignments,analyze_story_project,story_evidence)
from vnvoice.contextual_translation import context_rows,context_blocks
from vnvoice.smart_translation import translate,export_bundle
from vnvoice.video_tools import Cue


def av(scores):
    audio=dict(source=['clip'],rows=[dict(start_ms=0,end_ms=1600,row=1,label='A',locked=False)])
    frames=[dict(actual_ms=i*40,status='face_present' if scores else 'no_face_detected',
                 faces=[dict(tracklet=j) for j in range(len(scores))]) for i in range(40)]
    tracks=[dict(tracklet=j,raw_logits=[x for x in values for _ in range(10)])
            for j,values in enumerate(scores)]
    visual=dict(source=['clip'],schema=4,cancelled=False,bursts=[
        dict(start_ms=0,end_ms=1600,audio_status='available',frames=frames,
             asd=dict(status='experimental_scores',tracks=tracks))])
    return audio,visual


class AV(unittest.TestCase):
    def test_stable(self):
        a,v=av([[3,3,3,0],[0,0,0,0]])
        a['rows'][0]['locked']=True
        orig=deepcopy((a,v))
        r=fuse(a,v)['results'][0]
        self.assertEqual((r['tracklet'],r['support_blocks'],r['locked']),(0,3,True))
        self.assertEqual((a,v),orig)

    def test_switch(self):
        r=fuse(*av([[5,5,5,0],[0,0,0,3]]))['results'][0]
        self.assertEqual((r['competing_blocks'],r['status'],r['tracklet']),(1,'ambiguous_visual_evidence',None))

    def test_peak(self):
        r=fuse(*av([[12,0,0,0]]))['results'][0]
        self.assertEqual((r['support_blocks'],r['tracklet']),(1,None))

    def test_phone(self):
        r=fuse(*av([]))['results'][0]
        self.assertEqual((r['audio_label'],r['status']),('A','no_visible_face_audio_retained'))

    def test_rebind(self):
        a,v=av([[3]*4])
        old=dict(fuse(a,v),scored_windows=[[0,1600]],sampling={})
        a['rows'][0].update(row=2,label='B')
        r=rebind_evidence(a,[(0,1600)],old)['results'][0]
        self.assertEqual((r['row'],r['audio_label'],r['support_blocks']),(2,'B',4))
        a['rows'].append(dict(row=3,label='C',locked=False,start_ms=1500,end_ms=5000))
        with self.assertRaises(ValueError):rebind_evidence(a,[(0,1600)],old)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):fuse(*av([[3,3,float('nan'),3]]))


class Story(unittest.TestCase):
    text='Lâm Phong nói: “Đi thôi.” “Ta biết.” “Đừng sợ.”'
    def test_correct(self):
        rows=parse_story(self.text)
        first=rows[1]
        retain_confirmed(rows,[(first.start,first.end,first.text,'Tô Vân')])
        self.assertEqual([s.speaker for s in rows if s.kind=='dialogue'],['Tô Vân']*3)
        self.assertEqual(len(confirmed_assignments(rows)),1)
        self.assertEqual(story_evidence(rows[-1])[0],'Tiếp lời sau xác nhận')
        self.assertEqual(''.join(s.text for s in rows),self.text)

    def test_two_anchors(self):
        a=parse_story(self.text)
        retain_confirmed(a,[(x.start,x.end,x.text,name) for x,name in zip([a[1],a[3]],['Lan','Hải'])])
        self.assertEqual([s.speaker for s in a if s.kind=='dialogue'],['Lan','Hải','Hải'])
        self.assertEqual(len(confirmed_assignments(a)),2)

    def test_clear(self):
        a=parse_story('“Đi thôi.” “Được.”')
        a[0].speaker='Lan';a[0].review='confirmed'
        self.assertEqual(refresh_quote_runs(a),1)
        a[0].speaker='Chưa xác định';a[0].review='pending';a[0].method='manual'
        self.assertEqual(refresh_quote_runs(a),1)
        self.assertEqual(a[-1].speaker,'Chưa xác định')

    def test_stop(self):
        for s in ['“Đi thôi.”\n“Được.”','“Đi thôi?” “Được.”','“Đi thôi.” *** “Được.”','“Đi thôi.” “Được.” Hải đáp.']:
            a=parse_story(s)
            a[0].speaker='Lan';a[0].review='confirmed'
            refresh_quote_runs(a)
            self.assertNotEqual([x for x in a if x.kind=='dialogue'][-1].speaker,'Lan')

    def test_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            r=parse_story(self.text)[1]
            result=analyze_story_project(self.text,Path(d)/'s.db',chapter_id='1',
                   confirmed=[(r.start,r.end,r.text,'Lan')])
            self.assertEqual(result[-1].speaker,'Lan')
            self.assertEqual(result[-1].review,'suggested')


class Translation(unittest.TestCase):
    def setUp(self):
        self.c=[Cue(i*1000,i*1000+1000,str(i),speaker='A') for i in range(6)]
        self.c.append(Cue(18000,19000,'new',speaker='A'))
        self.done={i:str(i) for i in range(6)}

    def test_gap(self):
        self.assertEqual(context_blocks(self.c),[0]*6+[1])
        self.assertFalse(context_rows(self.c,[6],self.done)['context_before'])
        self.assertFalse(context_rows(self.c,[5],self.done)['context_after'])
        self.assertFalse(context_rows(self.c,[6],self.done)['speaker_examples'])
        self.c[-1].start_ms-=1
        self.assertTrue(context_rows(self.c,[6],self.done)['context_before'])

    def test_prior(self):
        self.c[-1].text='0'
        r=context_rows(self.c,[6],self.done)
        self.assertTrue(r['speaker_examples'][0]['prior_block'])
        for c in self.c: c.speaker='Chưa xác định'
        self.assertFalse(context_rows(self.c,[6],self.done)['speaker_examples'])

    def test_web(self):
        rows=export_bundle(self.c,'zh','vi','film','')['lines']
        self.assertEqual([x['id'] for x in rows if x.get('context_break')],[6])

    def test_payload(self):
        payloads=[]
        def fake(p,*_):
            content=json.loads(p['contents'][0]['parts'][0]['text'])
            payloads.append(content)
            return json.dumps([dict(id=x['id'],text='ok') for x in content['lines']])
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,LOCALAPPDATA=d):
            out=translate(self.c,'zh','vi','test','model','film','',6,None,None,fake,{'film':'Dịch'})
        self.assertEqual(len(payloads),2)
        self.assertTrue(payloads[-1]['lines'][0]['context_break'])
        self.assertFalse(payloads[-1]['context_before'])
        self.assertEqual([(c.start_ms,c.speaker) for c in out],[(c.start_ms,c.speaker) for c in self.c])


if __name__=='__main__': unittest.main(verbosity=2)
