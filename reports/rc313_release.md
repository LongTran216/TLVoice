# RC313 – High Performance Voice Studio (voice preprocessing and validation)
Base: RC312. No additional dependencies or model files. Local LLM remains hidden. No change to RC282 dubbing strategy or RC307 media repair as inherited.

## Implemented
- `voice_sample_quality.py`: replace quadratic pair search with sorted interval sweep and per-duration Fenwick prefix-min indexes. Same disjoint-window eligibility, quality/length/sum/gap/start ranking, including rounded floating point ties and original iteration order. Fixed three duration categories; O(n log n) selection, O(n) auxiliary memory. Candidate acoustic scoring remains unchanged. Used in speaker_turn_context, not neural inference.
- `voice_reference_quality.py`: finite PCM fast path avoids allocating a sanitized copy in signal-only validation (used by long-form TTS). Nonfinite PCM retains exact previous invalid-count and peak behavior. Reference quality refresh signatures additionally track device, inode and ctime. Windows ctime semantics differ; not proof of content integrity.
- `voice_scan_worker.py`: snapshot includes device and ctime, preventing some stale library refreshes after source changes. Existing deletion/recovery policy unchanged.

## Benchmark
`PYTHONPATH=src python scripts/benchmark_rc313_voice.py /path/to/RC312/VNVoice` (Linux, synthetic 180s mono 16k PCM, not speech, no model). See rc313_benchmark.json. End-to-end sample selection median of 3: 0.423320 -> 0.169263 s. Isolated pair ranking 5,990 synthetic windows: old single run 4.688197 s -> new median of 3 0.025913 s. Signal-only WAV validation median of 7: 0.008410 -> 0.002872 s. Same selected samples and signal metrics. Not evidence of faster real TTS synthesis, gender accuracy, or Windows performance.

## Verification
328 selected pytest cases pass (12.46 s). Seven new test cases cover 400 randomized parity trials, floating-point tie, mono/stereo finite and nonfinite WAV, cancellation and metadata replacement. AST 791 Python files. Ten key modules byte-identical to RC312: engine, subtitle_dubbing, autonomous, production_emotion, tts_idle, subtitle_ai, video_ocr, character_director, audio_mixer, pipeline. See rc313_tests.txt.

## Remaining / release limitations
Incremental source candidate, not full High Performance Voice Studio acceptance. No change to actual neural inference, cache of generated utterances, model lifecycle, voice-library GUI, mixer or dubbing algorithm. No Windows/DPI/portable test, no real VieNeu/Whisper/Sherpa models, no full pytest rerun (PySide6 and ONNX Runtime absent). No actual speech accuracy dataset. Prior outstanding items remain: recognition real video, story candidate solver and 500 adjudicated labels, resource coordination, editor, subtitle removal, encoding, GUI and packaging. RC314 should address Professional Video Workspace and continue unresolved RC311–313 tasks rather than abandoning them.
