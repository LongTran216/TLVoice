"""Compare verified Q8 variants on user-labelled cue intervals; no auto-download."""
import argparse
import csv
import json
import time
from pathlib import Path
from vnvoice.voice_classifier import Classifier, SpeechGate, analyze_cues, LABELS, UNKNOWN, model_spec


def metrics(expected, actual):
    if len(expected) != len(actual) or not expected:
        raise ValueError('Cần các dòng tham chiếu và kết quả tương ứng')
    if any(x not in LABELS for x in expected) or any(x not in (*LABELS, UNKNOWN) for x in actual):
        raise ValueError('Nhãn không hợp lệ')
    counts = {k:{v:0 for v in (*LABELS, UNKNOWN)} for k in LABELS}
    for ref, pred in zip(expected, actual): counts[ref][pred] += 1
    n = len(expected)
    correct = sum(counts[k][k] for k in LABELS)
    unknown = sum(counts[k][UNKNOWN] for k in LABELS)
    wrong = n-correct-unknown
    return dict(total=n, correct=correct, wrong=wrong, unknown=unknown,
                accuracy=correct/n, coverage=(n-unknown)/n,
                accuracy_assigned=correct/(n-unknown) if n>unknown else None,
                confusion=counts)


def read_reference(path):
    regions, labels = [], []
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            a, b = int(row['start_ms']), int(row['end_ms'])
            label = {'male':LABELS[0], 'female':LABELS[1]}[row['label'].strip().lower()]
            if a < 0 or b <= a: raise ValueError('Timecode tham chiếu không hợp lệ')
            regions.append((a,b)); labels.append(label)
    if not regions or len(set(regions)) != len(regions): raise ValueError('Cần vùng tham chiếu độc lập, không trùng')
    ordered = sorted(regions)
    if any(a < prev_b for (_,prev_b),(a,_) in zip(ordered,ordered[1:])):
        raise ValueError('Các vùng tham chiếu không được chồng lấn')
    return regions, labels


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--media',required=True); p.add_argument('--reference',required=True)
    p.add_argument('--v1',required=True); p.add_argument('--v2',required=True)
    p.add_argument('--ffmpeg',default='ffmpeg'); p.add_argument('--output',required=True)
    args=p.parse_args()
    regions, expected=read_reference(args.reference)
    report={'method':'independent cue classifier + Silero VAD; not full diarization', 'variants':{}}
    for variant,path in [('v1',args.v1),('v2',args.v2)]:
        start=time.perf_counter()
        model=Classifier(variant=variant,path=path)
        load=time.perf_counter()-start
        gate=SpeechGate(); start=time.perf_counter()
        result=analyze_cues(args.media,regions,args.ffmpeg,classifier=model,gate=gate)
        elapsed=time.perf_counter()-start
        report['variants'][variant]={'sha256':model_spec(variant)[1], 'load_seconds':load,
            'processing_seconds':elapsed, **metrics(expected,[r[0] for r in result]),
            'rows':[dict(start_ms=a,end_ms=b,reference=ref,prediction=pred,score=score)
                    for (a,b),ref,(pred,score) in zip(regions,expected,result)]}
        del model,gate
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print(output)

if __name__=='__main__': main()
