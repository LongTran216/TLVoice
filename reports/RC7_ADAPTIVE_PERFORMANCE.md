# RC7 Adaptive Performance – verification
Base: RC7 HY-MT CPU Provisioning. No dependency changes. OPUS-MT remains removed.

26 targeted pytest tests passed (OCR extraction, real FFmpeg/Tesseract where installed, timing refinement, translation mocks, resource policy, new cache tests). Python source compileall passed. Full regression initially returned 523 passed, 1 failed, 1 skipped. The failure was inherited: a static test expected a forced Chinese source selection removed with OPUS-MT. Updated the test to verify Chinese availability and the independent enabled source selector. Final full regression: 524 passed, 1 skipped (26.89 seconds).

Synthetic cache workload: 100 image inputs, 10 distinct exact images; 10 reader calls and 90 cache hits. This is a controlled invocation count, not a real inference or speed benchmark. Translation test: 3 cues, 2 calls; preserves timing and speaker metadata. Exact OCR cache uses SHA-256 of pixel bytes plus shape/dtype, bounded to 128 results per pass. Translation cache 512 results per job, same text and speaker, no persistent memory; existing HY-MT prompt is per cue without scene context. Reuse can reduce variation in repeated phrases. No model settings changed. CPU profiles retain conservative caps, do not implement global live resource scheduling.

Not validated: Windows Qt GUI, real HY-MT inference, real film benchmark, adaptive RAM eviction, persistent Tesseract, durable translation checkpoint, model cache across tasks, all remaining roadmap items. No claim of RC7 release acceptance.
