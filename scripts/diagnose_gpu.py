"""Print local VNVoice GPU/engine capabilities as JSON."""
import json
from vnvoice.gpu_runtime import runtime_profile
print(json.dumps(runtime_profile(), ensure_ascii=False, indent=2, default=str))
