# RC7 rc22 media decode safety
Base: rc21 Windows Install Verification. No dependencies changed.
- OCR sampling, native PTS, still preview and timeline thumbnails disable non-video streams on input; explicit mapping on output.
- ASR uses strict decode, one retry for AAC diagnostics, timestamp-aware resampling on retry, validated nonempty PCM WAV, cancellation, atomic publish and warning. Recovery is lossy and timing not guaranteed. No recovery cache or global Qt log filter.
- 30 targeted tests passed (Linux); AAC corruption simulated, real clean WAV and previously supplied 1920x1080 video tested: 8 frames at 4 fps over 2 seconds; audio 892.6925625 s; video probe 892.633333 s. No AAC corruption reproduced on that file.
- compileall passed. Full regression not run; Windows, actual damaged AAC, model inference and portable acceptance outstanding. Preserve backlog.
