"""Seeded differential OCR and speaker review checks; run against RC310 and RC311."""
from pathlib import Path
import sys
if not any(Path(p, "vnvoice", "__init__.py").is_file() for p in sys.path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import random,json,hashlib
from vnvoice.video_ocr import build_cues,hybrid_match
from vnvoice.video_tools import Cue
from vnvoice.speaker_alignment import propose_splits
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T
rng=random.Random(311)
variants=['你好世界今天很好','你好世界明天很好','你好世界今天很子','', 'Noise','2','12','你好','Xin chào','HELLO']
outputs=[]
for i in range(300):
    fps=rng.choice([2,5,10,24]);n=rng.randint(10,500)
    samples=[]; pos=0
    for j in range(n):
        pos+=rng.choice([1,1,1,2]);samples.append((pos,rng.choice(variants),rng.choice([.2,.45,.83,.86,.98])))
    outputs.append(build_cues(samples,fps,(pos+1)/fps,language=rng.choice([None,'chi_sim','chi_sim+eng'])))
for i in range(200):
    words=[W('你好！',100,800),W('我来了。',1000,1800)]
    cues=[Cue(0,2000,rng.choice(['你好！ 我来了。','你好？ 我来了。','你好！  我来了。','different']))]
    turns=[T(0,900,'A'),T(rng.choice([850,950]),2000,'B')]
    out=propose_splits(cues,words,turns,punctuation=rng.choice([True,False]),adaptive=rng.choice([True,False]))
    outputs.append([{'row':p.row,'speakers':p.speakers,'parts':[vars(c) for c in p.parts]} for p in out])
print(hashlib.sha256(json.dumps(outputs,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest())
