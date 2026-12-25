# RC314 – Professional Video Workspace (timeline performance increment)
Base RC313. No new dependencies or models. AI cục bộ remains hidden. RC282 dubbing and RC307 source integrity inherited unchanged.

## Implemented
- `timeline_math.py`: one-entry waveform geometry cache per audio track, strong source-array references, invalidates when arrays are replaced or zoom/offset/range/size/duration changes. Canvas replaces peak arrays rather than mutating them. Cached pixel peaks preserve prior aggregation exactly. Indexed row lookup preserves first match; existing viewport ordering retained. Compute clipped/merged dirty strips for previous and new playhead.
- `pro_timeline.py`: integrate waveform caches for source and narration tracks, use indexed row lookup for selection/group drag preview, avoid rebuilding cue index when supplied list is unchanged, request only old/new playhead repaint strips. Qt may still execute paintEvent traversal; no claim of proportional GPU/CPU paint savings.
- `timeline_media.py`: retain NumPy float64 peak buffers across PCM chunks and convert once at output, instead of repeatedly converting lists. Public API returns lists; same bin mapping, clipping, cancellation and FFmpeg behavior.

## Benchmark
Same-process synthetic microbenchmark `PYTHONPATH=src python scripts/benchmark_rc314_timeline.py`; median of 5. See rc314_benchmark.json. 300 repeated geometry calculations with fixed viewport 0.494898 -> 0.0000701 s (warm cache, excludes Qt paint). 1000 row lookups among 30000 cues 0.442108 -> 0.000109425 s (index build 0.011147 s separately). 180s 4kHz synthetic PCM 4096 bins: 0.0417134 -> 0.00568142 s (excludes FFmpeg). Outputs equal. No inference, real editor FPS or Windows benchmark.

## Verification
259 selected pytest cases passed, 5 new tests (200 randomized viewport parity, invalidation, row lookup, PCM parity, dirty strip bounds). Regression includes real FFmpeg thumbnail/audio extraction, typography, mixer, media integrity, story, recognition and voice. No PySide6/ONNX Runtime installed in current environment: Qt integration, full pytest, real AI inference, Windows/DPI and Portable Offline are not accepted. AST and ZIP checks recorded separately. No changes to typography layout, inspector visual design, actual video decoding, TTS model inference or subtitle removal. No benchmark of accuracy on real stories or speaker data. Remain pending from RC311–313: unified narrative evidence/500 gold labels, real ASR/OCR moving background, Sherpa quality, resource coordination, TTS cache/lifecycle. RC315 should focus Smart Media Processing and continue outstanding work. Incremental source candidate, not full Professional Video Workspace acceptance.

AST: 793 Python files parsed. 12 critical modules byte-identical to RC313: engine, subtitle_dubbing, autonomous, production_emotion, tts_idle, subtitle_ai, video_ocr, character_director, audio_mixer, pipeline, voice_sample_quality, voice_reference_quality.
