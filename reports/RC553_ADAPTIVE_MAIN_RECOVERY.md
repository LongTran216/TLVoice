# RC553 – Demand-adaptive main recognition recovery

Scope: the selective main ASR recovery path when high-recall gap scanning is enabled. Normal, music, explicit point and gap recovery remain unchanged.

- Local call, audio and wall limits adapt to planned gap/row jobs, capped by the remaining shared InferenceDirector allowance and existing hard ceilings (180 calls, 240 seconds PCM, 240 seconds measured inference). No extra model; no unrestricted retries. The demand estimate is a heuristic, not measured CPU prediction.
- Empty VAD-supported gap retry uses contiguous source PCM with up to 600 ms context on each side instead of repeating the isolated raw gap. Only whole rows contained within the gap survive projection; the existing agreement and overlap checks still apply. Context can increase audio cost; rows crossing the target are rejected.
- When confirmation is denied, retain plausible candidates for the existing optional independent verifier. The shared director still enforces its limits.
- Final VAD coverage counts are reported after postprocessing. Not a measure of transcription accuracy or a guarantee of missing speech.

Controlled fake-backend comparison, 60 s PCM, six independent 1 s gaps, same shared high-recall budget of 12 calls: RC552 8 calls / 4 accepted gaps / 2 deferred; RC553 12 calls / 6 accepted gaps / 0 deferred. Both require two successful calls per accepted gap. Extra work is deliberately allowed; neither a runtime nor CER benchmark. For fully covered VAD, zero optional calls. Context retry fixture uses 1 s + 2.2 s + 1 s PCM, rejects outside row and requires matching confirmation; conflicting text is not inserted.

Tests: RC4xx 889 passed; RC5xx plus RC149 and RC356 352 passed, 2 skipped. Five new tests. Linux, synthetic PCM/mock ASR, no real Whisper or Windows GUI acceptance. The independent verifier may still be budget-limited; no full unified rewrite, no guarantee that all suspected gaps are resolved. Existing limits still apply. No additional installation.
