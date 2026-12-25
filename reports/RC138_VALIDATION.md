# RC138 – Workflow Completion: opt-in TTS export verification
Base: exact RC137 Resource Director source ZIP. Version 18.0.6rc138.

## Implemented
- Existing optional Whisper Vietnamese content-review checkbox now also applies to interactive subtitle dubbing export. No new UI panel. When disabled, no extra recognition is performed.
- Export checks selected voice clips after pause/clause recovery and before tempo fitting/mixing. Flagged ASR disagreement blocks publication and lists original cue numbers; existing output remains intact. This is a conservative review gate, not proof of TTS errors. User can listen and disable the option if warranted.
- Include quality option in interactive dubbing fingerprint. Retry remains review-only; no unverified replacement during export quality check.
- Progress reserves one work unit per cue for the optional ASR check; no extra inference for progress. Review-only retry progress remains stage-level.

## Verification
132 focused tests passed, including three new parameterized cases with mocked TTS/ASR and actual WAV/FFmpeg processing. These cover enabled-pass, enabled-block (old output preserved), disabled (no verifier call), monotone work units and output sample count. AST validation recorded in test report. No new dependencies.

## Outstanding RC137 items
- System-wide CPU/RAM admission, model lifecycle across subprocesses, dynamic scheduling, cross-configuration production reuse: unchanged.
- AI speech/music separation, deeper adaptive VAD, OCR-only recall, real-film CER/WER/recall benchmark: unchanged.
- Casting accuracy benchmark, partial audio rendering and listening comparison: unchanged.
- TTS content verification: expanded to interactive export only; batch configuration, verification cache, final post-tempo/mix verification and real model validation outstanding. Optional quality gate adds actual inference cost; default-disabled path does not.
- Independent bilingual tracks, resize subtitle region, unified project state, Windows UI validation: unchanged.
- Complete progress across all engines, full regression, Portable Offline acceptance: outstanding.
No full-suite, Windows GUI or real AI inference performed. No claim of completion of all backlog or measured end-to-end speedup.
