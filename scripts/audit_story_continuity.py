"""Export unlabeled adjacent-turn review candidates; never treat predictions as gold."""
import argparse, json, sys, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_unified import UNKNOWN

def audit(text, rows):
    result=[]
    for i in range(2,len(rows)):
        a,g,b=rows[i-2:i+1]
        if a.kind==b.kind=='dialogue' and g.kind=='narration' and not g.text.strip() and a.speaker not in (UNKNOWN,'Hệ thống','Hiệu ứng âm thanh') and b.speaker==UNKNOWN:
            result.append(dict(start=b.start,end=b.end,previous_speaker=a.speaker,previous_method=a.method,context=text[max(0,a.start-500):min(len(text),b.end+500)],target=b.text,expected_speaker=None))
    return dict(source_sha256=hashlib.sha256(text.encode()).hexdigest(),unlabeled=True,count=len(result),items=result)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    text=a.source.read_bytes().decode('utf-8-sig'); rows=parse_story(text)
    with a.output.open('x',encoding='utf-8') as f:json.dump(audit(text,rows),f,ensure_ascii=False,indent=2)
if __name__=='__main__':main()
