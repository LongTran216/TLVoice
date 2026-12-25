# 18.0.6rc2 — Precision ASR Recovery
Base: 18.0.6rc1 Integration Preview. No dependency changes.
- Whisper hotwords from UI (max 600 chars), direct ASR and Hybrid.
- Adaptive/precise Whisper scans uncovered intervals >=0.65s using local Silero, blocks <=15s. Two decoding settings must agree and pass confidence checks. Original segments preserved; only new hypotheses added. Budget includes both decodes (15% adaptive, 30% precise, max 180 seconds total audio inference, not wall time). VAD scan overhead separate. Short one-character hypotheses are intentionally not auto-added.
- Optional independent Paraformer/SenseVoice check of newly recovered spans only; exact normalized text agreement required. Primary model released first. Model files must be installed locally. No automatic download. This conservative check can miss valid speech.
- Semantic split at punctuation with complete word coverage and at least one second elapsed. No forced alignment, no automatic long-gap merges.
- Audio dock actions moved to separate row; minimum height derived from sizeHint, no fixed 30px. Windows DPI not verified.
- 60 targeted tests passed (synthetic/mock ASR; no actual model inference). Full suite timed out at >22% after 12 seconds, no result for remainder. Python compileall passed.
- Unresolved: actual CER and recall on supplied Test(3).ass and source video, independent engine inference, adaptive preprocessing, CTC forced alignment, ASR resume, robust semantic merging, project glossary persistence, quality inspector, prior 16-item backlog, Windows/DPI and Portable Offline. No Stable claim.
