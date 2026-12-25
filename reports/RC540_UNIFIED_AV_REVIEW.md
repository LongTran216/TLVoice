# RC540 – Unified AV Identity Review

Run from VNVoice after installing visual models with INSTALL_VISUAL_SPEAKER.bat --sface:

    REVIEW_SPEAKER_UNIFIED.bat "D:\clip.mp4" audio-report.json visual-report.json anchors.json unified-review.json

Inputs and anchor manifest follow RC529/RC539 contracts. Output must not exist. Defaults: 64 acoustic attempts, 24 face windows (48 face samples). The acoustic review runs before the SFace reader is initialized. No new model or dependency. The visual comparison report now includes all eligible pair relations, not only label anomalies. Joint warnings require agreement on the same cue pair; disagreement is reported separately. Duplicate PCM, incomplete reference banks, overlapping cue intervals and missing voice identities cannot corroborate a visual relation. The acoustic-only audit remains available. `audio_only_rows` means no associated visual link, not proven offscreen speech. No automatic edits, real-world identity identification, or persisted face vectors.

Limitations: thresholds inherited from RC539 are experimental; joint results are not calibrated probabilities. Requires manually confirmed anchors and existing ASD report. No GUI integration or automatic one-click partitioning. No actual model inference or Windows GUI verification in this release. Linux tests use synthetic embeddings. No real-world accuracy, speed or peak RAM claim.
