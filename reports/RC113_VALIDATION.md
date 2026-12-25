# RC113 – Smart Media Compatibility

Base: RC112. No added Python dependencies.
- Explicit AAC-LC 48 kHz MP4 conversion in Nguồn video; original untouched, video stream copied.
- Optional batch pre-stage, persisted checkpoint and source signatures; disabled by default to preserve existing workflows.
- Validates codec, dimensions, channels, duration and relative A/V start offset (150 ms tolerance); strict full decode of output audio; atomic publishing and cancellation.
- Invalidate dialogue/caption cache when restoring editor history.

Validation: 35 focused tests passed (see RC113_TEST_RESULTS.txt). Real FFmpeg synthetic AAC conversion, video packet hash comparison, batch resume and rejection of multitrack inputs. No actual problematic SBR sample, no Windows/Qt or AI inference test, no full regression. Not an automatic SBR detector: user must enable conversion. Sources with extra tracks, >2 channels, unavailable stream timing metadata, or MP4-incompatible video codecs can be rejected. Re-encoding audio is lossy and cannot recover missing source information. No shared cache across all engines or group mouse drag in this release; remaining RC107–112 backlog retained.
