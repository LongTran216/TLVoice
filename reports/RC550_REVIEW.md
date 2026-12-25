# RC550 – Selective AV reuse and audio fallback

- Reuse complete SFace comparison reports in the opt-in session cache, keyed by visual runtime, exact selected observations and verified SFace checksum. Combined serialized limit remains 4 MiB. No embeddings or face crops saved. Invalid or partial results are not reused. Acoustic review remains fresh (its existing embedding cache remains available).
- If no eligible 1.6-second independent window exists, unified review can run acoustic-only with confirmed reference samples, without requiring visual models. No joint resolution proposal is possible without visual comparisons.
- GUI: report indicates SFace reuse or audio-only; no additional controls. Existing three budget modes retained.
- Not a new diarization engine, automatic one-click speaker assignment or measured real-world speedup. Real models and Windows GUI still require acceptance tests.
