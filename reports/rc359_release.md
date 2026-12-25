# RC359 – Independent Gap Review

Explicit selected independent engine in bulk missing-region review. Release Whisper before loading Sherpa ASR; only residual target windows; exact-zero skip; 32 inference calls / 120 seconds maximum; preserve Whisper results on verifier failure. SenseVoice requires speech event; Paraformer has no event verification. Independent-only text uses provisional region boundaries, never word timestamps; bulk selection excludes these proposals. All insertion remains manual. Explicit source language required; missing/unsupported model warns without download. No new dependencies.

75 selected tests passed, including mocked worker integration and model failure. No real model inference, Windows GUI, full pytest or portable offline verification. No measured recall improvement. No independent-stage checkpoint; limits may defer windows.
