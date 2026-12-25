# Requirements matrix
| ID | Requirement | RC6.1 status / acceptance |
|---|---|---|
| CORE-01 | Modular architecture, worker isolation, job orchestration, checkpoint, cancellation | Partial; process lifecycle and recovery tests required |
| CORE-02 | Resource governor, model manager, cache, installer | Partial; Windows CPU/RAM benchmark needed |
| UI-01 | Responsive navigation, consistent theme, all workspaces | Partial; DPI and resize tests needed |
| UI-02 | Multi-track timeline, seek, subtitle drag/trim, zoom, snap, undo/redo | Implemented in Video Studio; Qt runtime unverified |
| UI-03 | Real thumbnails, original and dubbed waveform, cached background generation | Pending |
| UI-04 | Track mute/hide, music, removal ranges | Pending; subtitle lock implemented |
| UI-05 | Preview/inspector/table synchronization | Partial; runtime test needed |
| UI-06 | Removal workspace, ROI and comparison, all-tab redesign | Pending |
| ASR-01 | Forced alignment, selective retry, timing, duplicates, noise | Partial; real WER/CER and timing benchmarks needed |
| SPK-01 | Embedding, three modes, merge/split, manual locks, cross-episode identity, retry, casting | Partial; DER benchmark needed |
| TTS-01 | Adaptive timing, retry, pitch, quality, cache, pronunciation | Partial; VieNeu real output tests needed |
| TTS-02 | Multitrack mixer, ducking, LUFS, synchronization | Pending/partial |
| VIS-01 | FFmpeg-first removal, multi/dynamic ROI, quality checks, encoding | RC7; pending completion |
| PROJ-01 | Project format, automation, asynchronous secure API | RC8; pending |
| DEP-01 | Offline portable, installer, model packaging | RC9; pending validation |
| QA-01 | Integrated Windows UI, real media/model, performance, portable | Not accepted |

RC6.2 update: UI-03 partial: eight actual source thumbnails and 256 original audio peak bins, background extraction and memory cache. Dubbed waveform, persistent cache and cancellation pending. DEP-01 partial: installer transcript and strict smoke check added; Windows execution and external OCR binaries pending. All other open requirements remain open.

RC6.3: UI-01 matched design/source controls; UI-02 improved cue move and zoom; UI-03 narration waveform and fixed aspect thumbnail tiles. DEP-01 persistent PATH and CPU check. All remain partial pending Windows GUI tests. No new ASR/speaker algorithm work.

RC6.4: rounded clips and viewport sampling implemented; GUI acceptance pending.

RC6.5: UI-01 nested options scroll removed; UI-03 original audio viewport waveform added; DEP-01 Sherpa preflight and model download command corrected. GUI and real model acceptance pending. No other requirement closed.
