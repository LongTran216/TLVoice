# RC716 – Adaptive Performance Intelligence

Base: RC715. Scope: Gemini contextual history selection. Previously each request sorted completed IDs and scanned preceding rows twice. New source index by normalized (speaker, text) and speaker uses binary search, then checks live completed membership. Built lazily once per translate call; no extra inference, same policy and checkpoint identity. Source cues must remain unchanged during the call. Sparse checkpoints can still require backward scanning; additional memory is linear in source cue count.

Validation: 39 passed in 1.88s (Python 3.13.5 Linux). Includes 500 seeded random comparisons with previous history selection and live checkpoint update/removal. Benchmark synthetic 12,000 unique cues, eight speakers, batches of 80, 149 context requests, five runs each, median including index build: RC715 0.176002458 s; RC716 0.015679533 s (11.22x, 91.09% reduction). Index peak traced allocations 2,735,496 bytes (~2.61 MiB). Not an AI inference or Windows benchmark. No new dependencies/models. No checkpoint format change.

Outstanding: full system suite, Windows DPI, real ASR/TTS and Gemini benchmarks, offline HY-MT optimization. This is a scoped source release, not a complete offline runtime.
