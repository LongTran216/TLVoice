"""Synthetic regression fixtures; no model inference or accuracy claims."""
import unicodedata
from vnvoice.precision_content import classify, temporal_content
from vnvoice.subtitle_benchmark import compare
from vnvoice.video_tools import Cue

pairs=[('1.5','15'),('-5','5'),('now here','nowhere'),('không ăn','khôngăn'),('1,000','1000'),("can't",'cant'),('你好？不是','你好不是')]
def legacy(s): return ''.join(c for c in unicodedata.normalize('NFC',s).casefold() if c.isalnum())
old=sum(legacy(a)==legacy(b) for a,b in pairs)
new=sum(classify(a,b)=='match' for a,b in pairs)
print(f'False lexical matches on {len(pairs)} targeted pairs: RC1011={old}, RC1012={new}')
assert old==7 and new==0
ref=[Cue(0,1000,'甲'),Cue(2000,3000,'乙')]
pred=[Cue(2000,3000,'甲'),Cue(0,1000,'乙')]
r=compare(ref,pred); t=temporal_content(ref,pred)
print(f"Misplaced text fixture: global CER={r['cer']:.2f}, missed_ms={r['coverage']['missed_ms']}, temporal CER={t['cer']:.2f}")
assert r['cer']==0 and r['coverage']['missed_ms']==0 and t['cer']==1
