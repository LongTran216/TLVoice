# RC1066 H — Cognitive Scene Reasoning (source checkpoint)

Revision H changes the scene AI review pipeline, not the deterministic offline attribution parser. It does not claim a new model or improved measured attribution accuracy.

## Changes
- Balanced character-distance context, core window up to 3400 characters and full source context up to 5200; no cross-boundary rows, no duplicated targets, no truncation of oversized turns.
- Deterministic prioritization of unknown-rich groups before weak existing suggestions. Semantic-scene suggestions stay in the unknown priority class for stable resume. No speculative labels are passed as trusted anchors; automatic protected anchors contradicted by the independent ledger are suppressed in the prompt.
- Reader pass focuses on scene events, references and conversational relationships; author pass independently reconstructs speech ownership and viewpoint. Same model, no prior answer passed; agreement is not a proof of correctness.
- Independently grounded speaker candidates supplement the existing index. Existing exact source citation and role conflict gates retained. Cross-paragraph postposed tags not used as direct anchors in validator. Truncated model response explicitly rejected. New checkpoint policy v7 invalidates old-policy cache keys; previous databases are not deleted.
- Reports separate planned/processed targets, two-pass agreements, changed suggestions, requests and remaining groups. New optional full-story preset caps requests at 2000; not a guarantee of complete attribution. Default mode unchanged. Confirmed roles remain locked.
- Added planning benchmark and managed real-Qwen benchmark with checkpoint support.

## Actual source benchmark
Same Test/source.txt SHA-256 735300d79888dd048163fe52a6f9a0de88afcc54ad8525e0c944b56bb556477e, 637185 characters, 5949 segments. G/H 273/244 groups, 2200/2200 eligible targets, worst-case two-pass 546/488 requests. For 100 new requests at two per group: 382/598 targets, 301/545 unknown targets. Mean source context increases from 3650.8 to 4410.3 characters; aggregate source context increases from 996672 to 1076124 characters. Fewer requests does not guarantee lower model runtime. Offline unknown unchanged: 1807. Full source preserved.

Reference file reports/rc1066_h_assistant_reference.json: 89 selected dialogue/thought spans in the early part of the supplied novel, annotated by the assistant reading the text; not human-validated or a representative sample. Offline baseline 53 matching predictions, 36 abstentions. No Qwen output measured. The reference is included to enable future paired evaluation and may require correction by the user.

## Commands (Windows)
- VERIFY_RC1066.bat
- BENCHMARK_RC1066_COGNITIVE_SCENE.bat "D:\Test\source.txt"
- VERIFY_AI.bat (existing runtime); INSTALL_AI.bat only if runtime/model absent
- BENCHMARK_RC1066_QWEN.bat "D:\Test\source.txt" 100 "reports\rc1066_h_assistant_reference.json"
- For whole-story budget change 100 to 2000. Exact reference offsets only valid for the original source with the digest above. Checkpoint file is reused for the same verified runtime and input; source/model/policy/prompt changes invalidate entries.

## Limits
306 selected regression tests pass in Linux container, including mocked AI and managed runtime tests. No actual GGUF or llama executable present; no measured inference speed, accuracy gain, RAM peak, Windows GUI, audiobook export or complete regression suite. No VnCoreNLP integration. This is a source checkpoint, not production/portable release. 100% correctness remains an unverified goal.
