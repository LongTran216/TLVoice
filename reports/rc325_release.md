# RC325 – Compact Recognition Status & Diagnostics (source candidate)

Baseline: RC324 Voice Reference & Checkpoint Integrity.

- Compact ASR/Hybrid completion status in both Video & Dubbing and Recognition. The screenshot example becomes: `Đã nhận dạng 791 câu thoại · 22 dòng cần kiểm tra · Xem báo cáo.` Technical VAD, beam, gap scan, recall, Whisper inference, optional inference and verification metrics are no longer concatenated into the status labels.
- Numeric allow-list diagnostics are saved in the existing ASR quality report (`metrics.recognition_diagnostics`), including on rejected/empty results. No new transcript or raw evidence content in these metrics. Open Công cụ → Kiểm tra & báo cáo… → Lịch sử báo cáo. Existing detailed coverage reports are unchanged. Unresolved evidence, possible omissions, skipped no-VAD regions and failed gap scan remain visible as report-only issues, not artificial subtitle row flags.
- Preserve existing row highlighting, speech map, VAD track visibility, subtitle export/autosave, source/timing rejection and manual-only diarization. No change to native inference or subtitle timestamps.
- Harden quality report history against excessive JSON nesting/overflow, and stage formatting against abnormal numeric counters.
- No dependency/model changes; local AI remains hidden, dubbing implementation unchanged.

Verification: 157 selected regression cases passed, 1 skipped (PySide6 unavailable); 7 new tests, including executing the actual completion callback with simulated widgets; 809 Python files parsed. No native AI or live Qt/Windows/DPI/Portable validation; full pytest not run. Screenshot metrics are user-provided examples, not a benchmark. Recognition quality/speed, native TTS, speaker accuracy, scene reasoning and other system-wide RC324 backlog remain open. This is a scoped candidate, not completion of the broader Deep Recognition & Workspace roadmap.
