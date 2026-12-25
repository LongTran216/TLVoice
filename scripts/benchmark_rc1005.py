"""Compare AV report rebinding against the supplied RC1004 source archive."""
import ast,sys,json,time,statistics,zipfile
from vnvoice import visual_speaker_workspace as ws


def run(path):
    with zipfile.ZipFile(path) as z:
        src=z.read('VNVoice/src/vnvoice/visual_speaker_workspace.py')
    tree=ast.parse(src)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('_eligible_windows','profile_summary','rebind_evidence')]
    env={'__name__':'vnvoice.visual_speaker_workspace','__package__':'vnvoice'}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'rc1004','exec'),env)
    output=[]
    for n in [500,5000,20000]:
        report=dict(source=['demo'],rows=[dict(start_ms=i*2000,end_ms=i*2000+1600,
                     label=str(i%4),row=i+1,locked=False) for i in range(n)])
        selected=ws.balanced_intervals(report)
        old=dict(source=report['source'],sampling={},scored_windows=[],results=[
            dict(start_ms=a,end_ms=b,status='no_visible_face_audio_retained') for a,b in selected])
        data={'cues':n,'windows':len(selected)}
        reference=None
        for version,fn in [('rc1004_ms',env['rebind_evidence']),('rc1005_ms',ws.rebind_evidence)]:
            times=[]
            for _ in range(7):
                t=time.perf_counter()
                result=fn(report,selected,old)
                times.append((time.perf_counter()-t)*1000)
                if reference is None:reference=result
                if result!=reference:raise RuntimeError('Report mismatch')
            data[version]=round(statistics.median(times),3)
        output.append(data)
    print(json.dumps(output,indent=2))


if __name__=='__main__':run(sys.argv[1])
