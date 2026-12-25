"""Run RC145 acceptance harness against the selected installed VNVoice source."""
from pathlib import Path
import os
import sys
import importlib.util
root=Path(__file__).resolve().parents[1]
selected=Path(os.environ.get('VNVOICE_BENCHMARK_ROOT',str(root))).resolve()
sys.path.insert(0,str(selected/'src'))
# Load the current profiler even when targeting an older installed version.
prof = importlib.util.spec_from_file_location('vnvoice.stage_profiler',root/'src'/'vnvoice'/'stage_profiler.py')
prof_module = importlib.util.module_from_spec(prof)
sys.modules[prof.name] = prof_module
prof.loader.exec_module(prof_module)
# Load the same boundary scorer on both targets, including subset identities.
scorer = importlib.util.spec_from_file_location('vnvoice.subtitle_benchmark',root/'src'/'vnvoice'/'subtitle_benchmark.py')
scorer_module = importlib.util.module_from_spec(scorer)
sys.modules[scorer.name] = scorer_module
scorer.loader.exec_module(scorer_module)
# Load current metrics on both targets, not a stale installed copy.
metrics = importlib.util.spec_from_file_location('vnvoice.recognition_benchmark_metrics',root/'src'/'vnvoice'/'recognition_benchmark_metrics.py')
metrics_module = importlib.util.module_from_spec(metrics)
sys.modules[metrics.name] = metrics_module
metrics.loader.exec_module(metrics_module)
# Same harness for both installations.
spec=importlib.util.spec_from_file_location('vnvoice.recognition_acceptance',root/'src'/'vnvoice'/'recognition_acceptance.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
raise SystemExit(module.main())
