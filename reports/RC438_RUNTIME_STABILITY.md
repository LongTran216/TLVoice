# RC438 – Runtime Stability

Base: RC437. Changes: resource_runtime.py tracks active nested TTS scope independently of outer task name. Both explicit unload and external-model requests are rejected while a TTS scope is active. At non-TTS outer admission, idle TTS is reclaimed if existing memory/profile policy requests it, before final admission. No inference configuration changes.

Validation: 7 new tests; 478 selected regression tests passed (RC400+ and selected runtime, lease and shared PCM tests). Initial implementation had a nested state cleanup bug; fixed and rerun. Python syntax checked. Tests use simulated engine/memory telemetry; no actual model or Windows measurements. No change to ASR, story, dubbing scheduling, GUI or dependency configuration beyond version. No new dependencies. Full suite and real model/Windows acceptance outstanding.
