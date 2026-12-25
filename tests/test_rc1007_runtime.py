import ast
import random
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from portable_build.archive_portable import publish
from vnvoice.dialogue_model import CaptionIndex
from vnvoice.video_tools import parse_time, srt_time, render_video


class Table:
    def __init__(self, pairs):
        self.data = pairs
        self.video_cues = self
        self.reads = 0

    def rowCount(self):
        return len(self.data)

    def item(self, row, col):
        self.reads += 1
        self.value = self.data[row][col]
        return self

    def text(self):
        return self.value


tree = ast.parse((ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8'))
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in ('_drag_caption_row', '_invalidate_caption_index'):
        exec(compile(ast.Module([node], []), 'main.py', 'exec'), globals())
        setattr(Table, node.name, globals()[node.name])


def scan(table, pos, drag, group):
    for i in range(table.rowCount()):
        try:
            a = parse_time(table.item(i, 0).text())
            b = parse_time(table.item(i, 1).text())
        except ValueError:
            continue
        if drag and i == drag[0]:
            a, b = drag[5]
        elif group and i in group[0]:
            a += group[3]
            b += group[3]
        if a <= pos < b:
            return i
    return -1


class Runtime(unittest.TestCase):
    def test_drag(self):
        rng = random.Random(7)
        data = [(srt_time(a), srt_time(a+150)) for a in rng.sample(range(4000), 100)]
        t = Table([('bad', 'bad')] + data)
        for single in (None, 0, 1, 50):
            for d in range(-100, 101):
                drag = (single,0,0,0,0,(200+d,300+d)) if single is not None else None
                group = (frozenset(range(0,80,2)),None,None,d)
                for pos in (200+d,300+d,rng.randrange(4200)):
                    self.assertEqual(t._drag_caption_row(pos,drag,group),scan(t,pos,drag,group))

    def test_cache(self):
        t = Table([('bad','bad'),(srt_time(0),srt_time(20))])
        drag = (0,0,0,0,0,(0,10))
        for i in range(100):
            self.assertEqual(t._drag_caption_row(i,drag,None),1 if i < 20 else -1)
        self.assertEqual(t.reads,3)
        t.data[0] = t.data[1]
        t._invalidate_caption_index()
        self.assertEqual(t._drag_caption_row(0,drag,None),0)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'VNVoice'
            (root/'data').mkdir(parents=True)
            (root/'.model').write_bytes(b'x'*256)
            dest = root.with_suffix('.zip')
            with patch('zipfile.ZIP64_LIMIT',64):
                publish(root,dest)
            with zipfile.ZipFile(dest) as z:
                self.assertIn('VNVoice/data/',z.namelist())
                self.assertEqual(z.read('VNVoice/.model'),b'x'*256)
                self.assertGreaterEqual(z.getinfo('VNVoice/.model').extract_version,45)
            old = dest.read_bytes()
            with patch.object(zipfile.ZipFile,'testzip',return_value='bad'), self.assertRaises(zipfile.BadZipFile):
                publish(root,dest)
            self.assertEqual(dest.read_bytes(),old)
            with self.assertRaises(ValueError):
                publish(root,root/'bad.zip')

    def test_render(self):
        from vnvoice import video_tools
        with tempfile.TemporaryDirectory() as tmp:
            src = str(Path(tmp)/'video.mp4')
            dst = str(Path(tmp)/'out.mp4')
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=160x90:rate=10:duration=1','-c:v','libx264',src],check=True)
            wav = str(Path(tmp)/'voice.wav')
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','sine=duration=1',wav],check=True)
            with patch('vnvoice.resource_runtime.cpu_budget',return_value=2), patch.object(video_tools,'_run_render',wraps=video_tools._run_render) as run:
                for args,expected in [(None,'2'),(['-c:v','libx264','-threads:v','1'],'1')]:
                    render_video(src,dst,narration=wav,output_frame=(720,1280),encoder_args=args)
                    cmd = run.call_args.args[0]
                    self.assertEqual([cmd[i+1] for i,v in enumerate(cmd) if v=='-threads:v'],['2',expected])
                    self.assertEqual(cmd[cmd.index('-filter_threads')+1],'2')
                render_video(src,dst,narration=wav)
                self.assertNotIn('-threads:v',run.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
