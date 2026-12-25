# RC1066 Revision K — Semantic History & Grounded Validation

Checkpoint from Revision J. No model or dependency additions. Enable chronological reading + disk evidence in the existing AI dialog to use the new history. Offline parsing is unchanged.

- `story_disk_evidence.py`: same-source, same-scene SQLite hypothesis table. Store only named proposals agreed in both passes with uniquely located citations; bounded historical retrieval, no future citations, no automatic promotion to fact. Reset and replay on a new run; cached responses reconstruct history in order. No cross-chapter inferred alias merging.
- `story_scene_ai.py`: reader receives unconfirmed historical hypotheses; author pass does not. Neither pass may cite them as independent evidence. Accept one exact citation covering a complete independently recognized named speech frame, subject to the existing contradiction checks. No relaxed acceptance for inferred pronoun anchors. Confirmed roles remain immutable.
- Checkpoint policy v10 intentionally invalidates v9 cache entries. Within v10, replay tested. Concurrent runs writing to the same evidence DB are not supported by this new table; use one AI task per project.
- Statistics: saved hypotheses and groups with memory are reported separately; a repeated attempt can increment group count. Two agreeing outputs from one model do not prove accuracy.

## Benchmark
Run `VERIFY_RC1066.bat` and `BENCHMARK_RC1066_SEMANTIC_HISTORY.bat "D:\Test\source.txt"`. Optionally supply original Revision J ZIP as second argument for baseline. Full-source grammar-derived mock provider returns a single verbatim citation; not an actual Qwen run. 5,949 rows, 2,200 eligible targets; K 82 agreements vs J 10, no new speaker proposals in either, 1,807 unknown unchanged. K 105 groups with hypothesis memory. This confirms integration, not semantic accuracy or RAM savings. See JSON report. Real Qwen, Windows GUI, portable runtime, peak RAM and independent accuracy remain unverified. Global identity merging and full author/reader world model remain incomplete.
