"""Build a review queue or score manually labeled character samples."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from vnvoice.character_director import parse_story
from vnvoice.story_review_set import sample_review, score_review

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['build','score']);p.add_argument('source',type=Path);p.add_argument('review',type=Path);p.add_argument('--limit',type=int,default=250)
    a=p.parse_args(); text=a.source.read_bytes().decode('utf-8-sig');rows=parse_story(text)
    if a.mode=='build':
        with a.review.open('x',encoding='utf-8') as f: json.dump(sample_review(text,rows,a.limit),f,ensure_ascii=False,indent=2)
    else: print(json.dumps(score_review(text,rows,json.loads(a.review.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
