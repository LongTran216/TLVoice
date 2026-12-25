"""A/B behavioral benchmark: run with PYTHONPATH pointing at the tested source.
Extract actual MainWindow methods so no Qt installation is needed. Widget doubles
and temporary source files isolate request freshness, not rendering or FPS.
"""
import argparse
import ast
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import Mock
import vnvoice
from vnvoice.media_integrity import source_signature


def run():
    root=Path(vnvoice.__file__).parent
    tree=ast.parse((root/'main.py').read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MainWindow')
    scope={'__name__':'vnvoice.main','__package__':'vnvoice','Path':Path,'QMessageBox':Mock()}
    names={'_subtitle_balanced_preview','_subtitle_comparison_state'}
    nodes=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'main.py','exec'),scope)
    result={}
    with TemporaryDirectory() as folder:
        src=Path(folder)/'source.mp4'
        for change in ('none','source','same_path','time','mode','region','schedule','new_request'):
            src.write_bytes(b'original')
            o=NS(remove_src=Mock(),remove_status=Mock(),remove_second=Mock(),remove_mode=Mock(),remove_coords=[Mock() for _ in range(4)],_remove_regions=[(2,3,20,30,0,2)],_remove_tool_request=0,_remove_source_stamp=source_signature(src),enqueue=Mock(),_subtitle_balanced_preview_ready=Mock())
            o.remove_src.text.return_value=str(src);o.remove_second.value.return_value=1
            o.remove_mode.currentIndex.return_value=3 if change=='schedule' else 2
            for w,v in zip(o.remove_coords,(2,3,20,30)):w.value.return_value=v
            o._subtitle_region_rows=lambda:list(o._remove_regions)
            if '_subtitle_comparison_state' in scope:o._subtitle_comparison_state=lambda:scope['_subtitle_comparison_state'](o)
            scope['_subtitle_balanced_preview'](o)
            kwargs=o.enqueue.call_args.kwargs
            if change=='source':o.remove_src.text.return_value='other.mp4'
            if change=='same_path':src.write_bytes(b'replacement')
            if change=='time':o.remove_second.value.return_value=2
            if change=='mode':o.remove_mode.currentIndex.return_value=1
            if change=='region':o.remove_coords[0].value.return_value=4
            if change=='schedule':o._remove_regions[0]=(3,3,20,30,0,2)
            if change=='new_request':o._remove_tool_request+=1
            kwargs['success']((b'original',b'preview'))
            result[change]=bool(o._subtitle_balanced_preview_ready.called)
    return {'version':vnvoice.__version__,'fixture':'actual callback bodies, mocked widgets, real temporary files','accepted':result,'valid_callbacks_accepted':int(result['none']),'stale_callbacks_accepted':sum(v for k,v in result.items() if k!='none'),'stale_cases':len(result)-1}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);args=p.parse_args()
    data=json.dumps(run(),indent=2);print(data)
    if args.output:args.output.write_text(data+'\n',encoding='utf-8')
