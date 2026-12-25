"""Offline packaging readiness report. Does not install or download anything."""
import json, os, sys
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'))
from vnvoice.model_manager import diagnostic
r=diagnostic(root)
python=Path(sys.executable)
r['python_runtime_bundled']=python.is_relative_to(root) if hasattr(python,'is_relative_to') else str(python).startswith(str(root))
r['offline_whisper_ready']=any(m['ready'] for m in r['whisper'])
r['python_base_bundled']=Path(sys.base_prefix).resolve().is_relative_to(root.resolve())
r['tools_bundled']=all(p and Path(p).resolve().is_relative_to(root.resolve()) for p in r['tools'].values())
from vnvoice.sherpa_models import missing
r['sherpa_missing']=missing(root/'models'/'sherpa_onnx')
r['inventory_ready']=bool(r['python_runtime_bundled'] and r['python_base_bundled'] and r['offline_whisper_ready'] and r['tools_bundled'] and all(r['libraries'].values()) and not r['sherpa_missing'])
r['portable_ready']=False
r['note']='Inventory only; actual offline inference, bundled tools and Windows GUI are not verified.'
out=root/'PORTABLE_AUDIT_REPORT.json'
out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'portable_ready':r['portable_ready'],'inventory_ready':r['inventory_ready'],'python_runtime_bundled':r['python_runtime_bundled'],'offline_whisper_ready':r['offline_whisper_ready'],'ffmpeg':r['tools']},ensure_ascii=False,indent=2))
print('Report:',out)
sys.exit(0 if r['inventory_ready'] else 2)
