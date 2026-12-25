# RC78 – Lazy Media & Resource Coordination
Base: RC77. No new dependencies.
- AudioPreview creates player/output at first use; empty seek/stop/pause do not initialize backend.
- LiveMix creates two slave players only on enable; reuses them thereafter.
- Native music inference shares process-local model lock and releases already loaded TTS before starting. Existing RAM guards unchanged. Standalone CLI does not import TTS merely to reclaim it.
- Gap recovery reserves two passes per candidate before admission but charges only executed passes; checkpoint gap namespace bumped to v2. Candidate caps unchanged. This may permit more candidates within existing cap, not a demonstrated speedup.
- Portable build and verifier name aligned to RC78; no Windows portable build performed.

Validation: 51 selected runtime/music/UI-static tests and 60 selected ASR/speaker/checkpoint tests passed; compileall and ZIP integrity checked. Qt objects tested with fakes/static checks, not real Windows. No real AI inference or timing/RAM/accuracy benchmark. Main video player and video view still initialize during startup. Root cause of RC76 exit not confirmed; RC77 manual recovery and diagnostics retained. Outstanding RC75 items including persistent ASR cache, full scheduler, batch/API parity, character auto matching, selective TTS regeneration, DPI and portable acceptance remain open.
