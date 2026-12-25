"""Export unresolved or newly proposed speech with context for manual annotation."""
import argparse,csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    source=a.source.read_text(encoding='utf-8-sig'); rows=parse_story(source)
    with a.output.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['start','end','type','proposed','method','before','text','after','verified_speaker'])
        for r in rows:
            if r.kind=='dialogue' and (r.speaker=='Chưa xác định' or r.method.startswith('context-narrative-') or r.method in ('context-scoped-identity','context-addressed-subject')):
                def safe(s): return "'"+s if s.startswith(('=','+','-','@','\t','\r')) else s
                w.writerow([r.start,r.end,r.subtype,safe(r.speaker),r.method,safe(source[max(0,r.start-300):r.start]),safe(r.text),safe(source[r.end:r.end+300]),''])
if __name__=='__main__':main()
