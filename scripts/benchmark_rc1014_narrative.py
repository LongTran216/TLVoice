"""Synthetic narrative policy benchmark; not a real-story accuracy estimate."""
import json
from vnvoice.character_director import parse_story, retain_confirmed
A='Lâm Phong'; B='Tô Vân'; U='Chưa xác định'

def run():
    cases={
        'vocative': (f'{A} nói: “Đi thôi.” “{A}, đợi đã!” “Ta còn việc.”',[A,U,U]),
        'alias_vocative': (f'{A} nói: “Đi thôi.” “Phong ca, đợi đã!”',[A,U]),
        'reply': (f'{A} nói: “Đi thôi.” “Vâng, thưa ngài.”',[A,U]),
        'question': (f'{A} hỏi: “Ai?!” “Ta đây.”',[A,U]),
        'mention_control': (f'{A} nói: “Ta đã gặp {B}.” “Nàng vẫn khỏe.”',[A,A]),
        'continuation_control': (f'{A} nói: “Đi thôi.” “Ta biết.”',[A,A]),
        'manual_correction': (f'{A} nói: “Đi thôi.” “{B}, đợi đã!” “Ta còn việc.”',[B,U,U]),
    }
    results={}
    for key,(text,expected) in cases.items():
        rows=parse_story(text,known_names=[A,B],aliases={'Phong ca':A})
        d=[r for r in rows if r.kind=='dialogue']
        if key=='manual_correction':
            first=d[0];retain_confirmed(rows,[(first.start,first.end,first.text,B)])
        actual=[r.speaker for r in d]
        results[key]={'expected':expected,'actual':actual,'match':actual==expected,
                      'unsafe_inherited':sum(a!=U and e==U for a,e in zip(actual,expected)),
                      'source_unchanged':''.join(r.text for r in rows)==text}
    return results
if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2))
