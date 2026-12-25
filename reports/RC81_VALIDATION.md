# RC81 – Coordinated AI Runtime & Speaker Cache

Base RC80. No new required libraries. Python 3.11 CPU-only remains target.

## Implemented
- Existing process-local RLock now supports cancellation before and during admission (poll 200 ms), including positional cancel arguments; logs waits >= 0.2 s. Releases lock on exceptions. Reentrant behavior retained. Existing TTS release policy retained; voice classifier and independent emotion analysis now participate, as do ASR, diarization, character profiles, TTS verification and external music. TTS core still uses existing blocking lock; this is not a universal scheduler or cross-process model pool. Inference cancellation remains engine-dependent.
- Sherpa full-audio diarization output cache under `VNVOICE_SPEAKER_CACHE/results` (default `data/speaker_cache/results` under app root). Key includes decoded WAV SHA-256, full SHA-256 of segmentation/embedding/optional verification model, count, package and release. Cache validates schema, checksum, duration, labels and scores; preserves overlaps. Model availability checked before cache lookup; skips import probe and worker inference on hits. FFmpeg still decodes audio on every call; hashing cost remains. Since Sherpa uses full audio, cue changes need not invalidate raw speaker turns; downstream cue assignment remains separate. Recheck source metadata and model/audio key before publication. Model metadata checks cannot defend against intentional concurrent mutation and restoration. Soft LRU 64 MiB/64 populated keys; active/locked entries may exceed target. No deletion of source/model files. Set `VNVOICE_DISABLE_SPEAKER_CACHE=1` before launch to bypass. No change to gender or clustering thresholds.
- Portable build/verify naming RC81. Existing legacy engines unchanged; no dependency restoration.

## Acceptance
113 selected tests passed in Linux container, including cancellation/lock recovery, cache identity/model change, corruption, mocked worker skip, previous ASR PCM/cache integration, speaker, emotion, quality and startup regressions. compileall and ZIP integrity checked. No real Sherpa or Whisper inference, Windows GUI, memory or timing benchmark. No measured accuracy gain.

## Outstanding
Full model scheduler including TTS cancellation, cross-process coordination beyond existing GUI guard, report-only ASR evidence cache, automatic character matching for all speakers, accuracy improvements validated on real data, selective TTS regeneration, Batch/API parity, preview/timeline and responsive DPI, Windows portable acceptance. RC76 exit cause not verified on Windows. Cache privacy: local speaker turn times/labels, not raw voice audio.
