# RC682 – Persistent Acoustic Evidence Fusion (partial)
- Persist primary Whisper words when existing capture is enabled, resume is on, and original clean PCM is used. Uses existing atomic checksum cache, 1 MiB per entry, maximum 100000 words. Oversized or invalid data is not saved; previous valid entry retained.
- Disk key includes source/model metadata, language, beam, sensitivity and installed faster-whisper/ctranslate2 versions. Metadata is not a full content hash. No persistent reuse without installed version metadata.
- Alignment and speaker review reuse persisted source words; current cue report filters to normalized text match and words contained within cue bounds. This is not a verification of spoken content, and punctuation/spacing differences are ignored.
- Selected regression tests: 19 passed. First run caught incorrect regex escaping, fixed.
- Not implemented: acoustic ranking, independent Balanced/Deep fusion, per-region inference checkpoint, total cache eviction. No actual ASR model benchmark or Windows GUI test. 
