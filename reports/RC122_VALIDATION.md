# RC122 – Adaptive Acoustic Recovery
Base: RC121 source archive. In recall_auto mode, prepare a third speech-band PCM view with existing FFmpeg processing. Decode it only for gaps where original/FFT agreement fails, including empty results. Accept two matching valid hypotheses with matching boundaries; retain unmatched hypotheses in coverage report. Record empty windows without asserting silence. Forward existing glossary hints to coverage decoding. Preserve original PCM, existing cues, and UI/batch settings. Clamp PCM reads to source length.

Validation: 28 focused tests passed, including four new simulated-decoder tests, existing FFmpeg preprocessing tests, Speech-First and production tests. Python syntax checked. No dependency added.

Limitations: same-model agreement is not independent verification; no actual Whisper inference, noisy-film CER/WER benchmark, GUI Windows test or full regression. Not neural vocal/music separation. No new overlap-window, per-gap resume, stereo, or independent-engine functionality. Prior backlog remains open. Extra filtering and third-pass decode may increase runtime.
