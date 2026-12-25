"""Explicit real-model smoke benchmark. Requires installed Qwen; no downloads."""
import json, time
from dataclasses import replace
from vnvoice.video_tools import Cue
from vnvoice.local_translation import local_translate_cues
from vnvoice.translation_quality import audit_translation


def main():
    source=[Cue(0,2500,'师父，弟子回来了。',speaker='A'),
            Cue(2600,5200,'你受伤了吗？',speaker='B'),
            Cue(5300,8000,'没有，只用了三天。',speaker='A'),
            Cue(8100,10800,'不要再冒险了。',speaker='B')]
    t=time.monotonic()
    out=local_translate_cues(source,'zh','vi','dubbing',progress=lambda n,m,s:print(f'{n}/{m}: {s}',flush=True))
    intact=len(source)==len(out) and all(replace(a,text=b.text)==b and b.text.strip() for a,b in zip(source,out))
    print(json.dumps({'seconds':round(time.monotonic()-t,2),'metadata_intact':intact,'rows':[{'source':a.text,'translation':b.text} for a,b in zip(source,out)],'advisory_issues':audit_translation(source,out,'zh','vi',duration_aware=True),'semantic_accuracy':'manual review required'},ensure_ascii=False,indent=2))
    return 0 if intact else 1

if __name__=='__main__':raise SystemExit(main())
