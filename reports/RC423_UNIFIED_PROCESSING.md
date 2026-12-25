# RC423 – Unified Processing Optimization

Directional per-parse cache shares immutable role evidence, including misses, between clause attribution and interaction graph. Default processing skips already assigned or ineligible rows; no cache allocation unless graph consumers requested. No new inference rules, model, dependencies or UI/media changes. Existing experimental modules retained for compatibility.

310 tests passed (`PYTHONPATH=src:. pytest -q tests/test_rc4*.py`); first invocation without project root on PYTHONPATH failed to import audit CLI, corrected invocation passed. All nine corpus/mode output+observer hashes match RC422; 1,542,504 characters and 11,657 segments preserved. Named proposals 63/229/535, unchanged. No independent accuracy validation.

Median of three runs per mode, both versions run concurrently in development Linux environment, timings subject to contention, not Windows benchmark. Seconds by story (Chí Cao, Đô Thị, Biến Thân):

| Mode | RC422 | RC423 |
|---|---|---|
| Default | .3169/.6235/.9543 | .3077/.5686/.9619 |
| Observers | .5655/1.4324/2.6443 | .5658/1.3607/2.5680 |
| All experiments | .4613/1.4502/2.5230 | .4260/1.4888/2.4489 |

No measured RAM improvement, no Windows/DPI/model/full-suite acceptance. Anonymous identity, coreference, untagged dialogue and independent gold set remain outstanding. No user novel contents bundled.
