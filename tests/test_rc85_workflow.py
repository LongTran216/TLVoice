from dataclasses import asdict
import pytest
from vnvoice.ocr_region_memory import remember, lookup, valid_region
from vnvoice.subtitle_recovery import plan, confirm, apply_recovery
from vnvoice.video_tools import Cue

class Settings(dict):
    def value(self,k,d): return self.get(k,d)
    def setValue(self,k,v): self[k]=v

def test_memory(tmp_path):
    s=Settings(); p=tmp_path/'video';p.write_bytes(b'abc')
    remember(s,p,(0,.7,1,.2)); assert lookup(s,p)==(0,.7,1,.2)
    p.write_bytes(b'new content'); assert lookup(s,p) is None
    s['ocr/region_history']='invalid'; assert lookup(s,p) is None
    remember(s,p,(0,.7,1,.2)); assert lookup(s,p)

@pytest.mark.parametrize('r',[(0,0,0,1),(0,.9,1,.2),(0,0,float('nan'),1),None])
def test_invalid_region(r): assert valid_region(r) is None

def report(cues):
    return dict(visual_original=[dict(start_ms=1000,end_ms=3000,text='我男朋友就在外面',confidence=.96,count=3,review=False)],result=[asdict(c) for c in cues])

def test_cross_cue():
    cues=[Cue(1100,1500,'男'),Cue(1600,2400,'朋友'),Cue(3200,3800,'走吧')]
    r=report(cues); p=plan(r);assert len(p)==1 and len(p[0]['original_group'])==2
    r['recovery_candidates']=confirm(p,[dict(event='speech',reference_text=p[0]['text'])],[dict(reference_text=p[0]['text'])])
    out,_=apply_recovery(cues,r,[0]);assert out==[Cue(1100,2400,'我男朋友就在外面'),cues[-1]]
    assert apply_recovery(cues,r,[])[0]==cues
    with pytest.raises(ValueError):apply_recovery([cues[0],Cue(1600,2400,'其他'),cues[-1]],r,[0])

@pytest.mark.parametrize('cues',[[Cue(1100,1500,'男',speaker='A'),Cue(1600,2400,'朋友')],[Cue(1100,1500,'男。'),Cue(1600,2400,'朋友')],[Cue(1100,1500,'外面'),Cue(1600,2400,'朋友')],[Cue(900,1500,'男'),Cue(1600,2400,'朋友')]])
def test_cross_reject(cues):assert not plan(report(cues))
