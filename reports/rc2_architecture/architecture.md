# VNVoice – Static Architecture Audit

> Static AST/import analysis only. Duplicate names and import cycles are review candidates, not proof of defects.

## Overview

- Python modules: **517**
- Internal import edges: **2025**
- `main.py`: **12,786 lines**, **878,993 bytes**
- `MainWindow` methods: **393**
- `MainWindow` span: **12,472 lines**

## MainWindow – largest methods

| Method | Lines | Range |
|---|---:|---:|
| `_video_tab` | 1275 | 3078–4352 |
| `_video_ai_tab` | 834 | 4602–5435 |
| `_settings_tab` | 299 | 11773–12071 |
| `__init__` | 288 | 74–361 |
| `_video_subtitle_completion` | 212 | 9210–9421 |
| `_video_speaker_report` | 199 | 8325–8523 |
| `_music_tab` | 191 | 10779–10969 |
| `_director_tab` | 185 | 1730–1914 |
| `_subtitle_removal_tab` | 179 | 2078–2256 |
| `_video_acoustic_workspace` | 170 | 8154–8323 |
| `_video_recognize` | 163 | 7227–7389 |
| `_audit_shared_model_cache` | 157 | 12073–12229 |
| `_video_unified_speaker_review` | 137 | 7888–8024 |
| `_video_recognize_done` | 125 | 7455–7579 |
| `_docs_tab` | 116 | 1485–1600 |
| `_launch_worker` | 114 | 660–773 |
| `_video_draw_caption` | 99 | 5829–5927 |
| `_video_alignment_done` | 98 | 9885–9982 |
| `_video_visual_speaker_review` | 94 | 8026–8119 |
| `_video_generate_dubbing` | 94 | 10351–10444 |
| `_task_done` | 88 | 893–980 |
| `_video_diarize_impl` | 88 | 7665–7752 |
| `_apply_preferences` | 85 | 12455–12539 |
| `_video_split_speakers_done` | 83 | 9756–9838 |
| `_clone_tab` | 82 | 1065–1146 |
| `_refresh_asr_verifiers` | 82 | 5477–5558 |
| `_video_collect_mixed_next` | 81 | 8959–9039 |
| `_video_dub_review_done` | 80 | 10446–10525 |
| `_video_recognize_regions_done` | 79 | 9641–9719 |
| `_tasks_tab` | 79 | 11404–11482 |

## Highest fan-in modules

| Module | Importers |
|---|---:|
| `media_integrity` | 60 |
| `resource_runtime` | 52 |
| `story_structure` | 52 |
| `story_unified` | 46 |
| `video_tools` | 43 |
| `speech_first` | 41 |
| `runtime_diagnostics` | 36 |
| `story_memory` | 33 |
| `decoded_audio_cache` | 27 |
| `atomic_storage` | 24 |
| `character_director` | 24 |
| `dialogue_recovery` | 23 |
| `asr_word_evidence` | 23 |
| `asr_checkpoint` | 23 |
| `story_scene_memory` | 20 |
| `cue_alignment` | 19 |
| `db` | 19 |
| `recognition_agreement` | 18 |
| `asr_recovery` | 18 |
| `model_manager` | 18 |

## Eager import cycles

- No eager cycles detected by this resolver.

## Full dependency strongly-connected components

- 213 modules: `acoustic_intelligence`, `acoustic_recovery_views`, `acoustic_rescue`, `acoustic_runtime`, `adaptive_asr`, `adaptive_batch`, `adaptive_recovery_plan`, `adaptive_speech_repair`, `asr_checkpoint`, `asr_consensus`, `asr_evidence_cache`, `asr_recovery`, `asr_runtime`, `audio_mixer`, `audio_tools`, `audiobook_workspace`, `autonomous`, `balanced_subtitle_removal`, …
- 2 modules: `acceptance_metrics`, `speaker_acceptance`
- 2 modules: `composer_cache_manager`, `composer_resources`
- 2 modules: `local_ai_runtime`, `story_narrative_v2`
- 2 modules: `model_cache_audit`, `model_quarantine`
- 2 modules: `visual_motion_evidence`, `visual_speech_probe`

## Public duplicate top-level names

- `Checkpoint`: `story_ai_checkpoint:21`, `subtitle_review_checkpoint:9`
- `Edge`: `story_dynamic_relationship:14`, `story_identity_graph:30`
- `NoRedirect`: `story_local_client:7`, `story_semantic:11`
- `TaskCancelled`: `task_runtime:5`, `task_supervisor:11`
- `TaskContext`: `task_runtime:7`, `task_supervisor:15`
- `Turn`: `story_interaction:11`, `studio_sessions:21`
- `acquire`: `rapid_model_cache:95`, `region_model_cache:118`
- `antecedent`: `story_context_coreference:30`, `story_coreference:14`
- `atomic_json`: `autonomous:71`, `emotional_dubbing:17`, `music_long:36`, `video_ocr:27`
- `audit`: `production_audit:28`, `story_reader_author:200`
- `benchmark`: `music_runtime:44`, `native_music:167`, `removal_benchmark:7`, `studio_tools_cli:58`, `tts_benchmark:39`
- `candidates`: `poppler_setup:9`, `speaker_auto_review:4`, `tesseract_runtime:8`, `visual_character_preview:5`
- `check`: `decoded_audio_cache:48`, `session_integrity:12`, `speech_first:9`, `story_scene_ai:26`
- `check_cancel`: `asr_setup:26`, `story_unified:22`, `subtitle_dubbing:12`, `video_ocr:32`
- `checkpoint_path`: `asr_checkpoint:107`, `story_ai_checkpoint:12`
- `classify`: `model_cache_audit:6`, `precision_content:20`, `recognition_outcome:17`, `recognition_source:8`
- `clear`: `context_resume:31`, `speech_evidence:26`
- `collect`: `story_context_coreference:46`, `story_reader_author:51`, `story_semantic_frames:72`, `story_source_ownership:102`, `story_world_identity:40`
- `compact`: `speaker_alignment:16`, `subtitle_reconstruction:10`
- `compare`: `subtitle_benchmark:94`, `tts_precision_benchmark:113`
- `connect`: `db:5`, `gemini_quota:14`
- `cue_coverage`: `dialogue_recovery:24`, `recognition_benchmark_metrics:11`, `recovery_benchmark:12`
- `cue_key`: `cue_timing_evidence:17`, `emotion_review:8`, `verified_strategy_memory:17`
- `dependencies`: `production_director:6`, `visual_model_setup:157`
- `digest`: `composer_cycle_cache:24`, `decoded_audio_cache:53`, `local_ai_runtime:18`, `native_music:30`, `subtitle_evidence_store:14`, `verified_strategy_memory:14`
- `download`: `asr_setup:72`, `local_ai_runtime:21`, `sherpa_models:37`
- `eligible`: `story_event_bridge:16`, `story_scene_ai:20`
- `evaluate`: `experimental_review_audit:9`, `quality_acceptance:18`, `recognition_benchmark_metrics:56`, `speaker_identity_audit:7`, `speech_benchmark:18`, `story_adaptive:43`, `story_ai_evaluation:5`, `subtitle_quality_gate:2`
- `evidence`: `asr_evidence_cache:39`, `story_discourse_grounding:146`
- `evidence_key`: `shared_alignment_evidence:12`, `visual_review_cache:41`
- `extract`: `asr_setup:119`, `timeline_media:197`
- `ffmpeg_available`: `audio_tools:31`, `video_tools:332`
- `fingerprint`: `cache_eviction:28`, `smart_translation:12`
- `folder_for`: `preferences:55`, `regional_acoustic_evidence:5`, `shared_region_cache:9`
- `fuse`: `fusion_review:49`, `visual_speaker_fusion:48`
- `identity`: `rapid_model_cache:31`, `speaker_result_cache:16`, `speech_pcm_identity:70`, `tts_calibration:11`
- `inspect`: `smart_video_encoder:12`, `studio_tools_cli:26`
- `install`: `hymt_translation:33`, `local_ai_runtime:69`, `native_music:70`, `sherpa_models:59`
- `inventory`: `engine_preflight_130:27`, `model_manager:89`, `model_quarantine:139`, `storage_director:20`
- `iou`: `visual_face_review:45`, `visual_tracklets:5`
- `key`: `asr_consensus:15`, `visual_review_cache:45`
- `key_for`: `composer_cycle_cache:17`, `story_ai_checkpoint:17`
- `load`: `character_memory:42`, `speaker_result_cache:67`, `verified_strategy_memory:30`, `visual_review_cache:51`
- `locate`: `audiobook_timeline:47`, `composer_timeline:17`
- `lookup`: `ocr_region_memory:21`, `review_alternatives:44`
- `main`: `acceptance_metrics:83`, `acceptance_suite:164`, `book_worker:237`, `dubbing_worker:156`, `engine_preflight_130:37`, `experimental_review_audit:52`, `health_cli:6`, `library_recovery_cli:8`, `local_ai_runtime:332`, `main:12739`, `media_batch_audit:41`, `model_smoke_worker:10`, `ocr_setup:98`, `precision_cli:8`, `production_audit:59`, `quality_acceptance:93`, `quality_cli:37`, `rapid_setup:59`, `recognition_acceptance:267`, `recovery_benchmark:58`, `release_gate:28`, `removal_benchmark:34`, `runtime_diagnostics:189`, `smart_media_inspector:63`, `speaker_acoustic_fusion:182`, `speaker_context_review:130`, `speaker_identity_audit:69`, `speaker_probe:7`, `speaker_worker:6`, `speech_benchmark:53`, `studio_tools_cli:85`, `subtitle_benchmark:102`, `subtitle_context_review:134`, `subtitle_removal:263`, `tts_benchmark:132`, `tts_precision_benchmark:192`, `unified_av_review:57`, `visual_face_review:112`, `visual_identity_review:60`, `visual_inspector:101`, `visual_inspector_gui:68`, `visual_model_setup:209`, `visual_speaker_fusion:127`, `visual_speech_probe:119`
- `make_stamp`: `pre_dub_timing:11`, `production_audit:8`
- `managed_review`: `local_ai_runtime:289`, `speaker_context_review:97`, `subtitle_context_review:101`
- `model_files`: `chinese_asr:14`, `sherpa_speaker:10`, `vocal_separation:56`
- `model_path`: `hymt_translation:23`, `local_ai_runtime:57`, `model_manager:23`, `voice_classifier:28`
- `normalized`: `cue_alignment:13`, `lyrics_alignment:14`, `semantic_speech:14`
- `plan`: `acceptance_suite:16`, `gemini_adaptive:48`, `music_long:13`, `speech_first:69`, `subtitle_recovery:10`, `visual_face_review:13`, `visual_speech_probe:13`
- `positive`: `model_smoke_evidence:7`, `recognition_quality_controller:15`
- `prepare_audio`: `decoded_audio_cache:85`, `visual_active_speaker:19`
- `probe`: `asr_setup:136`, `video_ocr:41`
- `propose`: `cue_alignment:71`, `speaker_acoustic_fusion:9`
- `prune`: `decoded_audio_cache:62`, `shared_region_cache:24`
- `reclaim`: `rapid_model_cache:59`, `region_model_cache:66`
- `record`: `cache_telemetry:17`, `library_transaction:28`, `quality_center:17`
- `release`: `rapid_model_cache:48`, `region_model_cache:55`, `tts_idle:75`
- `render_subtitle_dubbing`: `dubbing_worker:54`, `subtitle_dubbing:900`
- `request_review`: `speaker_context_review:11`, `subtitle_context_review:9`
- `request_translation`: `hymt_translation:79`, `local_translation:20`
- `resolve`: `story_discourse_grounding:173`, `story_narrative_resolution:14`, `story_reader_author:183`, `story_source_ownership:295`, `unified_av_resolution:94`
- `restore`: `composer_cycle_cache:100`, `model_quarantine:166`
- `retry_rows`: `recovery_ledger:52`, `speech_timing:59`
- `review`: `speaker_context_review:23`, `story_narrative_v2:376`, `subtitle_context_review:33`, `visual_face_review:87`
- `review_summary`: `speaker_alignment:379`, `story_ai_presets:5`
- `run`: `api:69`, `sherpa_speaker:14`, `unified_av_review:51`, `visual_speech_probe:69`
- `save`: `character_memory:56`, `speaker_result_cache:82`, `visual_review_cache:63`
- `scan`: `speech_first:17`, `visual_speech_probe:38`
- `scan_cached`: `recognition_rescan_cache:29`, `speech_map_cache:77`
- `shift_cues`: `subtitle_ai:770`, `timing_precision:51`
- `snapshot`: `cache_telemetry:26`, `speaker_report:7`
- `source_signature`: `decoded_audio_cache:32`, `media_integrity:10`, `timeline_media:20`
- `source_unchanged`: `decoded_audio_cache:39`, `media_integrity:16`, `timeline_media:23`
- `status`: `hymt_translation:27`, `rapid_model_cache:21`, `region_model_cache:24`
- `summary`: `gemini_quota:52`, `music_options:44`, `review_workspace:22`
- `touch`: `rapid_model_cache:88`, `region_model_cache:94`, `tts_idle:64`
- `translate_cues`: `hymt_translation:96`, `subtitle_ai:844`
- `update`: `context_resume:63`, `story_scene_perspective:125`
- `valid`: `rapid_setup:17`, `speaker_result_cache:53`
- `valid_interval`: `precision_asr:15`, `speaker_evidence_guard:5`
- `verify`: `hymt_translation:119`, `local_ai_runtime:138`, `native_music:39`, `subtitle_recovery:76`, `visual_model_setup:189`
- `windows`: `coverage_asr:37`, `recovery_attempt_evidence:10`, `voice_classifier:164`

## Large definitions (250+ lines)

| Module | Definition | Lines |
|---|---|---:|
| `main` | `MainWindow` | 12472 |
| `main` | `_video_tab` | 1275 |
| `subtitle_dubbing` | `render_subtitle_dubbing` | 968 |
| `deep_gap_recovery` | `recover_residual` | 912 |
| `main` | `_video_ai_tab` | 834 |
| `video_recovery_controller` | `VideoRecoveryMixin` | 715 |
| `pipeline_recovery` | `recover_selectively` | 678 |
| `subtitle_ai` | `transcribe_video` | 665 |
| `long_video_workspace` | `LongVideoWorkspace` | 514 |
| `story_workspace_controller` | `StoryWorkspaceMixin` | 509 |
| `pro_timeline` | `TimelineCanvas` | 449 |
| `pro_timeline` | `ProTimeline` | 446 |
| `coverage_asr` | `audit_coverage` | 404 |
| `autonomous` | `run_production` | 391 |
| `asr_recovery` | `recover_gaps` | 348 |
| `gap_batch_asr` | `recognize_packed` | 322 |
| `main` | `_settings_tab` | 299 |
| `main` | `__init__` | 288 |
| `character_director` | `parse_story` | 285 |
| `pipeline` | `synthesize_long` | 281 |
| `job_manager` | `JobStore` | 279 |
| `long_video_composer` | `compose_long_video` | 273 |
| `recall_verifier` | `confirm_pending` | 257 |
| `video_recovery_controller` | `_video_review_missing_regions` | 257 |
| `story_narrative_v2` | `_review` | 254 |

## Interpretation and safe refactor order

1. Extract cohesive UI controllers from `MainWindow` by feature area, preserving public slots and signal contracts.
2. Move video tab construction and video workflows first; then video AI review; then settings.
3. Add import-contract tests and GUI smoke tests after each extraction.
4. Consolidate only demonstrably equivalent helpers; keep domain-specific caches and leases separate.
5. Remove code only when import/use analysis and regression tests both establish it is dead.

## Limitations

The full dependency graph includes imports inside functions and classes; its strongly-connected components are not necessarily import-time cycles. Eager import cycles count only module-scope imports.
This report does not execute the GUI, model inference, FFmpeg/NVENC, or device-specific paths. Dynamic imports and runtime plugin loading may not appear in the graph.
