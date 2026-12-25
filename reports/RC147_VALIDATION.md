# RC147 – Speech & Background Intelligence
Base: RC146 source ZIP. Python package version 18.0.6rc147.

- Spectral profile: up to 128 sampled 40 ms frames; estimates out-of-band energy and spectral variation. These are signal heuristics, not a calibrated speech/music/overlap classifier.
- Adaptive Speech-First: adds local frequency-weighted VAD rescue for uncovered gaps with dominant out-of-band energy. Shares the existing 3 attempts / up to 4 s per attempt per scan-window budget with quiet rescue. Original PCM, existing speech detections and absolute sample coordinates are preserved. The filtered signal is used for VAD rescue, not replacement of primary ASR audio.
- Coverage: records spectral evidence for unresolved gaps with additional views; stereo-priority policy retained. No new source-separation model.
- Unified verification: optional contextual gap groups now share the verification ledger in selective modes, capped at 25% of initial region/time quota. Isolated gap audit, sentence completeness and suspicious-cue paths remain unchanged. Deep modes unaffected by new contextual cap. Budget records source-window duration, not total inference seconds or count of audio views.
- Fixed stage quota accounting across repeated select calls. Deferred contextual groups recorded explicitly. Primary recognition checkpoint identity bumped to rc147.
- No new dependency. Existing RC143 timing and RC144 Hybrid paths preserved.

## Verification
173 selected tests passed in Linux, including 5 new tests. Synthetic audio and mocked ASR/VAD; no actual AI model or Windows GUI acceptance. No measured end-to-end speed or CER improvement.

## Outstanding
True speech/music/noise classification, AI source separation, independent overlapping speaker alignment, full shared budget across all Whisper/Hybrid operations, dynamic OCR, GUI redesign, real model benchmark and complete suite acceptance remain outstanding. Context budget may reduce contextual recovery quality; compare against RC146 using benchmark before production deployment. Deep mode retains prior behavior.
