"""Compare identical speaker diagnostics against a supplied RC317 source file."""
import importlib.util
import sys
from pathlib import Path
from statistics import median
from time import perf_counter
from types import SimpleNamespace as S
import json
from vnvoice.speaker_quality import assess_cues


def main():
    spec=importlib.util.spec_from_file_location('rc317_speaker_quality',sys.argv[1])
    old=importlib.util.module_from_spec(spec); sys.modules[spec.name]=old; spec.loader.exec_module(old)
    turns=[S(start_ms=i*10,end_ms=i*10+30,speaker='A',support_score=.9) for i in range(20000)]
    cues=[S(start_ms=i*200,end_ms=i*200+500) for i in range(1000)]
    times=[]; results=[]
    for fn in (old.assess_cues,assess_cues):
        durations=[]
        for _ in range(5):
            t=perf_counter(); result=fn(cues,turns); durations.append(perf_counter()-t)
        times.append(median(durations)); results.append([vars(x) for x in result])
    assert results[0]==results[1]
    print(json.dumps(dict(rc317_seconds=times[0],rc318_seconds=times[1],identical=True,cues=len(cues),turns=len(turns),repetitions=5),indent=2))

if __name__=='__main__': main()
