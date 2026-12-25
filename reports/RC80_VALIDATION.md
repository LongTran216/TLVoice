# RC80 – Unified ASR Cache Workflow

Base RC79. No new required libraries.

## Implemented
- Optional shared decoded PCM cache under ASR checkpoint root `decoded_pcm`, enabled with existing ASR cache checkbox. Key includes SHA-256 of full source bytes, FFmpeg executable path/size/mtime/inode metadata and decoder policy. Cached WAV checksum, PCM format and final frame validated before atomic publication to temporary job path. AAC recovery output is not cached. Source metadata checked before/after; this is not a defense against intentional concurrent mutation with restored metadata. FFmpeg must be installed even for hits. Full source hashing and temporary audio copy still incur I/O, so speedup is workload-dependent.
- Uncompressed archive per cache entry with atomic replace. Best-effort LRU limits: 256 MiB/16 entries, single PCM <=128 MiB; active entry/locked files may exceed targets. Old checkpoint budget 512 MiB/128 keys remains.
- Per-engine consensus evidence cache under `consensus_evidence`, keyed by decoded WAV digest, engine/language, model file metadata, cues and selected indices, package/release identity. Verify model availability before reuse; validate checksums/row identity and recompute the conservative decision/report every time. No cache of missing models; no change to consensus thresholds. Separate evidence target 32 MiB/64 keys. Cache is opt-in via existing resume option; no caching for report-only independent ASR in this release.
- Version bump invalidates prior ASR stage keys; old files may be pruned by existing policy. No source/model deletion. Cache contains local audio and transcripts; protect the directory if handling private media.
- Portable build and verify names aligned, not built on Windows.

## Acceptance
75 selected tests passed in Linux container. Includes actual FFmpeg extraction + byte-identical cached WAV reuse, corruption/disabled-cache/cancel/AAC-recovery cases, mocked independent model inference reuse/invalidation and prior ASR, speaker, character and startup/runtime tests. No real AI inference, Windows GUI, DPI, memory or accuracy benchmark.

## Outstanding
Whole-model scheduler, report-only evidence caching, cross-process cache locking, automatic character matching across all speakers, new speaker accuracy algorithm, selective TTS regeneration, full Batch/API parity, preview/timeline improvements and Windows portable acceptance remain open. Existing RC76 exit cause has not been verified on Windows. No claim that cache improves recognition accuracy or measured speed.
