# RC682 completion revision
- Keeps original RC682 version and disk cache schema.
- Word evidence cache: best-effort eviction at 32 MiB or 64 entries; 1 MiB per entry unchanged. Successful disk reads refresh mtime. Only regular, unchanged, correctly named entries eligible for eviction; active entry protected. Reject linked/reparse paths using existing cache guard. Not a cross-process quota guarantee.
- Malformed JSON envelope (including array or scalar) treated as cache miss by word evidence reader.
- Cue matching rejects tokens crossing either boundary, even when remaining tokens match text. This is conservative, not an acoustic correctness proof.
- Initial regression caught an overescaped filename regex; fixed and reran.
- 24 selected regression tests passed; Python syntax check passed. Linux Python runtime, no Windows GUI or model inference. No ASR WER/CER or latency claim.
- Independent Balanced/Deep fusion, acoustic ranking, per-region inference checkpoints and full source/model content identity remain unimplemented. No new dependencies.
