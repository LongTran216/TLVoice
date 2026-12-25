# RC401 – Contextual Semantic Engine & Performance Director

## Implemented
- Explicit postposed speaker identification ("Người nói là ...") and named manner tags. Reuse the existing bounded subject/action-chain validator on the first complete postposed sentence with one indexed identity. Do not scan further narration or cross a blank paragraph. Manual, confirmed, imported and conflict rows protected; inconsistent evidence becomes pending. No new inferred labels used as anchors. Shared text-only identity index retained.
- A bounded pronoun/coreference prototype is included with tests but is not called by the default pipeline: it added zero suggestions on both corpora during trial and lacks adequate evidence of generalization. Do not enable without further evaluation.
- Acoustic ranking selects three longest target windows with heapq.nsmallest rather than sorting the entire target list. Same stable key and selected windows; no change to policy, budget or inference calls. No measured end-to-end speedup.

## Corpus replay (no supplied known names)
| Corpus | Characters | Rows | Dialogue-kind rows | Named suggestions RC400 -> RC401 | Unknown RC400 -> RC401 | Effects | Exact reconstruction |
|---|---:|---:|---:|---:|---:|---:|---|
| Do Thi Van Gioi Chi Ton |526205|3429|1714|212 -> 223|1462 -> 1451|40|yes|
| Bien Than Te Thien Dai Thanh |784308|7147|3573|485 -> 496|3064 -> 3053|24|yes|

Coverage only, not precision or recall. No manually confirmed gold set; 22 additional suggestions may contain errors. Comprehensive coreference, scene memory and semantic inference remain unfinished. No user text or project database included in the release.

## Verification
396 selected regression tests passed (see RC401_TESTS.txt). All Python files parsed successfully. No added dependency/model. PySide6 and faster-whisper unavailable here; full suite, Windows 11/DPI, GUI, model inference, actual CPU/RAM performance and portable offline acceptance not verified.
