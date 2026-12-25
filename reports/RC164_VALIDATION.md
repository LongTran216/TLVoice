# RC164 validation
- Baseline: RC163 source archive.
- 113 selected tests passed (Linux), including 15 new parametrized cases, document reader, chapter selection, chapter/chunk reuse, FFmpeg/audio pipeline, RC155–RC163 regressions. TTS mocked. See test_rc164_narration.py.
- Source compiled, ZIP integrity checked. No new mandatory packages.
- Not a full suite or Windows/GUI/real model/portable acceptance. No claimed speed or RAM reduction on real documents. Semantic boundaries are heuristics, pronunciation is limited and opt-in. New semantic plans intentionally invalidate old segmentation checkpoints; legacy flags retain old keys. No incremental reuse across edited source documents.
