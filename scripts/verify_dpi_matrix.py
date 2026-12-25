import os,sys,subprocess,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]; out=Path(os.environ.get('VNVOICE_DPI_OUTPUT') or root/'reports'/'dpi_matrix');out.mkdir(parents=True,exist_ok=True)
results=[]
for scale in ('1','1.25','1.5','1.75','2'):
    dest=out/('scale_'+scale+'.json');dest.unlink(missing_ok=True)
    env={**os.environ,'QT_SCALE_FACTOR':scale,'VNVOICE_WORKSPACE_REPORT':str(dest)}
    try:
        r=subprocess.run([sys.executable,str(root/'scripts/verify_workspace.py')],env=env,timeout=180)
        try:
            report=json.loads(dest.read_text(encoding='utf-8'))
            valid=(report.get('status')=='SMOKE_PASS' and report.get('qt_scale_factor')==scale and bool(report.get('checks')) and all(c.get('ok') is True for c in report['checks']))
        except (OSError, ValueError, TypeError, AttributeError): valid=False
        results.append({'scale':scale,'exit':r.returncode,'report':dest.name if dest.exists() else None,'valid':valid})
    except subprocess.TimeoutExpired:results.append({'scale':scale,'exit':'timeout'})
(out/'summary.json').write_text(json.dumps({'platform':sys.platform,'scope':'Qt scale simulation, not physical DPI certification','results':results},indent=2),encoding='utf-8')
raise SystemExit(0 if all(x['exit']==0 and x.get('valid') for x in results) else 1)
