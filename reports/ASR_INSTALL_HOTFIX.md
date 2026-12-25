# RC15 ASR installation hotfix
- Correct Paraformer factory parameter: paraformer= (not model=). SenseVoice retains model=.
- Preserve subprocess stderr/stdout on failure (last 16 KiB); retain cancellation and timeout.
- Reuse cached archives with matching URL and complete recorded size; legacy Paraformer archive size 77920048 from reported download. Extraction and inference remain mandatory.
- CLI displays percentage and MiB, continues installing remaining models and returns failure if any fail.
- Tests: 21 targeted tests passed on Linux, including signature mock and real subprocess failure capture. Sherpa native inference and Windows untested. No dependency changes. Base version remains 18.0.6rc15 (hotfix).
