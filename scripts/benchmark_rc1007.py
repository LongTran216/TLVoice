import sys, json, time, statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_rc1007_runtime import Table, scan, srt_time
data = [(srt_time(i*500),srt_time(i*500+450)) for i in range(5000)]
selected = frozenset(range(4450,4550))
cases = [(2250000+i,None,(selected,None,None,i)) for i in range(150)]
results = {}
for method in (scan,Table._drag_caption_row):
    times = []
    for _ in range(3):
        t = Table(data)
        start = time.perf_counter()
        rows = [method(t,*case) for case in cases]
        times.append(time.perf_counter()-start)
        assert rows == [4500]*150
    results[method.__name__] = dict(seconds=times,median=statistics.median(times),reads=t.reads)
print(json.dumps(results,indent=2))
