# RC1066 — Narrative Engine 2.6: Source Registry & Content Separation (candidate)

## Scope

- Add identities only from independently corroborated, unopposed original speech-clause witnesses. Do not import automatic speaker labels as ground truth. Keep the old registry for the main legacy inference pipeline: broad replacement was experimentally rejected because it removed previously supported roles. Late recovery only fills unknown/pending direct-tag rows with a newly grounded name and no competing actor.
- Use the expanded registry for retrieval in Engine 2.2's AI-first scene path, not as a new hard-veto ledger. Source-role hints are bounded pointers to exact narration spans, shared as source evidence for the two model passes, not answers from the other pass. They can be removed with optional memory on context overflow. Explicit independent addressee evidence may veto a proposed speaker.
- Separate a small set of translated onomatopoeic tokens from speech only when local narration contains physical impact, movement, spurt or acoustic evidence. Direct speech markers, traffic/braking context and blank-line boundaries limit this classifier. Laughter, shouts and ordinary vocatives are not automatically sound effects. This is a heuristic, not a comprehensive semantic classifier; users should verify effect/narration decisions in ambiguous scenes.
- Feedback ZIP includes source registry additions and source offsets in `identity_graph.json`. Text spans remain unchanged. Checkpoint policy changed; old AI results are not silently reused.

## Verification

```
VERIFY_RC1066.bat
BENCHMARK_RC1066_ENGINE26.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine25_Source_State_Candidate.zip"
BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 26 --both --budget 100
```

No new model dependency. See `reports/rc1066_engine26_benchmark.json` for actual offline measurements, explicit source offsets and a separately labeled empty-provider integration test. The 26/89 references informed prior development and are not independent accuracy estimates. Changing a segment from dialogue to sound is not a successful character assignment. Qwen inference, peak RAM, Windows 11 GUI, audiobook output, and independently labeled long-story accuracy remain unverified. This is a research candidate, not a production or portable release.
