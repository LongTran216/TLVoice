# RC1066 Revision I — Adaptive AI Memory & Narrative Evidence

Checkpoint source release, not a certified portable production build. No new model required if the pinned Qwen3.5-4B GGUF and runtime are installed.

## What changed

- Shared CPU runtime chooses `low` under 7 GiB available RAM, otherwise `balanced`; manual `speed` is available. Admission still conservatively requires max(5 GiB, GGUF size + 2 GiB). This is not a measured peak.
- Low: batch 128 / microbatch 64 / prompt cache disabled. Balanced: 256 / 128 / 256 MiB. Speed: 512 / 256 / 512 MiB. Flags are passed only if advertised by the installed executable's `--help`; actual flags logged to `logs/local_ai.log` and exposed for owned processes in metrics. FP16 KV is default. Q8 is explicitly opt-in and may fail on an incompatible runtime/architecture; no claim of quality parity. A failure must be checked in the log.
- All managed Qwen uses retain a single slot, CPU-only, shared admission, and owned-child shutdown. Story mode can explicitly select 4096 context; other shared uses retain 8192. 4K schedules up to 4 target rows and 2000 source characters per group. The managed story runtime checks actual template/token count via `/apply-template` and `/tokenize`, reserves output and 64 tokens, and refuses overlong requests instead of silently truncating source. Overflow stops the current run; select 8K or reduce the group size. No automatic 4K→8K switch yet. The 4K plan uses a smaller output budget and may return truncated replies; those are rejected. No prompt token estimate is presented as actual inference.
- Memory monitor samples available system RAM and child RSS during managed requests, with a guard before the next request when available Windows RAM is below 512 MiB. Sampling is not an OS-enforced memory ceiling, does not cover all startup peaks, and cannot guarantee OOM prevention. Checkpoints store valid completed AI phases, and profile changes invalidate the old namespace.
- Story UI includes chronological reading and a SQLite source-bound historical evidence index. The index is rebuilt transactionally from the current source and independent ledger, not from AI guesses. Each hint must precede the current context, be in the same detected scene, match a named candidate, and retain original offsets. Maximum 6 hints and 850 JSON characters (400 at 4K). Hints are advisory historical observations, not current presence or direct proof of speaker. This is not a complete persistent semantic world model. The original ledger is still built in RAM, so this does not demonstrate reduced total application RSS. Chronological mode is default in managed story UI; turn it off for unresolved-first scheduling. Existing offline parser and manual verified-service path are retained.
- Qwen remains a separate managed review action, after structural analysis. Dynamic unnamed character IDs and AI-produced long-term semantic facts are not implemented in this revision; no accuracy improvement claimed.

## Reproduce

`VERIFY_RC1066.bat` — targeted tests, not full Windows GUI test.

`BENCHMARK_RC1066_MEMORY.bat "D:\Test\source.txt" 8192 f16 100`

`BENCHMARK_RC1066_MEMORY.bat "D:\Test\source.txt" 4096 f16 100`

`BENCHMARK_RC1066_MEMORY.bat "D:\Test\source.txt" 8192 q8_0 100`

These run real inference if installed, with no response checkpoint reuse for fair measurements. Results are in `reports/rc1066_i_8192_f16_result.json` etc. Use the same source and budget, close other heavy tasks, and compare RAM samples, inference time, coverage, and reviewed reference accuracy. A fair quality comparison requires the same targets, not just equal call budgets. The benchmark CLI accepts `--gold` for an independently checked label set. The included 89 labels are assistant-generated reference labels, not independently confirmed.

`python scripts/benchmark_rc1066_adaptive_memory.py SOURCE --output report.json --reference reports/rc1066_h_assistant_reference.json` is a dry-run with mock empty replies and actual source, not Qwen inference. Data report: `reports/rc1066_i_adaptive_memory.json`. Runtime API reference: https://raw.githubusercontent.com/ggml-org/llama.cpp/b13043/tools/server/README.md

## Limitations

No local Qwen/GGUF or Windows runtime present in the test environment. No measured actual Qwen RAM reduction, quality or latency. No Windows GUI/portable acceptance. Offline attribution unchanged (1807 unresolved). The next step is real inference comparison and automatic context overflow recovery, then semantic memory and unnamed identity tracking.
