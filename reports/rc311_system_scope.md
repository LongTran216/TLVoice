# RC311 – task scope / release gate
This is an implementation/status inventory, not a comprehensive audit of every algorithm or GUI. Prioritize measurable gains with no new dependencies and preserve RC282 dubbing and RC307 media fix.

| Task | Source areas considered | RC311 implementation | Remaining acceptance |
|---|---|---|---|
| Story / audiobook | character_director, story_*, book_worker, narration_content_cache | Shared raw identity discovery; identical story and TTS input | Adjudicated accuracy, true candidate ranking, scene graph, dialogue solver, real audio |
| ASR | asr_checkpoint, asr_evidence_cache, recognition_director, recognition_performance, recognition_source, speech_evidence | Hybrid text evidence interval lookup; extraction unchanged | Native inference speed/accuracy, VAD/Sherpa evidence consolidation, real media |
| OCR | video_ocr, ocr_timing, ocr_region_memory | Bounded exact-string reuse in temporal consensus | Adaptive sampling, actual Tesseract wall time and accuracy |
| Speaker | speaker_alignment, speaker_embedding_cache, speaker_identity_verify | Bounded normalized word reuse in review | Sherpa clustering/gender quality, actual model |
| Preview / Timeline | preview_cache, interval_index | Metadata invalidation, limited and guarded eviction | Real GUI responsiveness, multi-DPI, thumbnails/waveform |
| TTS / voice library | narration_content_cache, book_worker, tts_memory | No inference change | Real CPU inference benchmark, reuse and voice management |
| Resource management / jobs | resource_runtime, task_runtime, production_runtime | Existing admission/cancellation unchanged | Resource orchestration audit, CPU/RAM live benchmarks |
| Dubbing / media integrity | subtitle_dubbing, autonomous, engine, asr_runtime, media_integrity | Preserved byte-for-byte | Real source video, end-to-end export |
| Other video / audio workspaces | Main/UI and existing engines | No new features | Removal, typography, mixer, encoding, music and workspace review |
| Portable | portable_build scripts | Version synchronized only | Actual Windows 11 build and offline execution |

Next priority RC312: actual ASR/OCR/Sherpa benchmark fixtures and native engine performance; selective verification and adaptive OCR sampling; keep story refactor progress and protect all current workflows. Do not claim an accuracy or whole-task speedup on synthetic microbenchmarks alone.
