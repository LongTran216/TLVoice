from concurrent.futures import ThreadPoolExecutor
from vnvoice.quality_center import record, recent
from vnvoice.translation_quality import audit_translation
from vnvoice.video_tools import Cue

def test_reports(tmp_path):
    source=tmp_path/'a.mp4'; source.write_bytes(b'a')
    root=tmp_path/'reports'
    with ThreadPoolExecutor(max_workers=4) as pool:
        paths=list(pool.map(lambda i:record(root,'ASR',source,[(1,'warning','test')],{'cue_count':i}),range(12)))
    assert len(set(paths))==12
    assert len(recent(root,source))==12
    assert all(r['status']=='review' for r in recent(root))
    source.write_bytes(b'changed')
    assert not recent(root,source)
    (root/'broken.json').write_text('{')
    assert len(recent(root,limit=3))==3
    assert not list(root.glob('*.tmp'))

def test_no_flags_not_pass(tmp_path):
    record(tmp_path,'Clone',None)
    assert recent(tmp_path)[0]['status']=='no_flags'

def test_translation_consistency():
    a=[Cue(0,1000,'孙悟空'),Cue(1000,2000,'孙悟空')]
    b=[Cue(0,1000,'Tôn Ngộ Không'),Cue(1000,2000,'Ngộ Không')]
    issues=audit_translation(a,b,'zh','vi',{'孙悟空':'Tôn Ngộ Không'})
    # Unknown roles cannot justify a same-speaker consistency warning.
    assert len(issues)==1 and issues[0]['row']==1
    assert issues[0]['warnings']==['Thuật ngữ ưu tiên chưa xuất hiện trong bản dịch']
    from dataclasses import replace
    a=[replace(c,speaker='A') for c in a]
    b=[replace(c,speaker='A') for c in b]
    issues=audit_translation(a,b,'zh','vi',{'孙悟空':'Tôn Ngộ Không'})
    assert len(issues)==1 and len(issues[0]['warnings'])==2
