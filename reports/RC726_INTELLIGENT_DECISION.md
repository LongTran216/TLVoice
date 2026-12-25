# RC726 – Intelligent Decision Core

Base: RC725. StageDirector now inspects all output paths even when dependencies are scheduled or checkpoints absent. It records blocked root causes and affected stages. Production stops before stage execution if any destination is observed unreadable or non-regular. Checkpoints remain intact for resume; normal runtime validation remains authoritative. No new models/dependencies.

Tests: 131 passed in 7.30s (RC700–726 selected files), including four new tests and FFmpeg integration: replace final output with directory, remove ASS, confirm no stages executed, remove directory and resume. 37 direct tests passed (overlaps). No Windows GUI or real-model benchmark. Preflight is conservative and cannot guarantee future write permission or detect all large-file corruption; it stops the whole workflow even if independent branches could run. Extra metadata/signature reads may cost time.
