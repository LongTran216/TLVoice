"""Read-only narrative audit; no source text or personal names in report by default."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from vnvoice.character_director import parse_story
from vnvoice.story_adaptive import evaluate
from vnvoice.story_structure import content_type


def audit(source, rows, labels=None):
    cursor=0; types=Counter(); methods=Counter(); pending=Counter(); offsets=[]; assigned=0; eligible=0
    for r in rows:
        if r.start!=cursor or not r.start<r.end<=len(source) or r.text!=source[r.start:r.end]:
            raise ValueError('Non-contiguous or changed source')
        cursor=r.end; kind=content_type(r); types[kind]+=1
        if kind not in ('dialogue','thought'):continue
        eligible+=1; methods[r.method]+=1
        if not r.speaker or r.speaker=='Chưa xác định':
            pending[r.method]+=1; offsets.append(dict(start=r.start,end=r.end,subtype=kind,method=r.method))
        else:assigned+=1
    if cursor!=len(source):raise ValueError('Source incomplete')
    result=dict(characters=len(source),segments=len(rows),types=dict(types),eligible=eligible,assigned=assigned,
                coverage=assigned/eligible if eligible else None,methods=dict(methods),pending=dict(pending),unresolved=offsets)
    if labels is not None:
        e=evaluate(source,rows,labels);result['evaluation']=dict(asdict(e),precision=e.precision,coverage=e.coverage)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--labels');p.add_argument('--output');a=p.parse_args()
    source=Path(a.source).read_bytes().decode('utf-8');labels=json.loads(Path(a.labels).read_text(encoding='utf-8')) if a.labels else None
    report=json.dumps(audit(source,parse_story(source),labels),ensure_ascii=False,indent=2)
    if a.output:
        dest=Path(a.output)
        if dest.resolve() in {Path(x).resolve() for x in (a.source,a.labels) if x}:raise ValueError('Cannot overwrite input')
        with dest.open('x',encoding='utf-8') as f:f.write(report+'\n')
    else:print(report)

if __name__=='__main__':main()
