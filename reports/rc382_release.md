# RC382 – Native TTS Signal Integrity

Base: RC381. No new models or dependencies. No changes to ASR, speaker clustering, subtitle timecode, speed, pitch, denoise policy, or RC282 mixing logic.

## Changes
- Pre-encoding guard rejects empty/non-numeric/NaN/Inf arrays. Bounded finite-check chunks, no normalization, trim, or rejection of quiet finite samples.
- Same-directory staged WAV output with readable nonempty WAV validation and atomic replacement. Existing target survives inference/save/validation/publication failure. WAV validation is not a proof of perceptual quality or complete signal fidelity.
- Long-form synthesis with optional signal verification retains the existing maximum two attempts for InvalidSynthesisAudio; other exceptions and disabled verification are not retried. No new auto-retry in subtitle dubbing.
- RC373 SDK fixture now writes real PCM WAV and emits arrays rather than placeholder bytes.

## Verification
- 132 selected tests passed (8.59 s), including 20 new parameterized cases, mock SDK and actual soundfile WAV I/O; no failures in selected run. See rc382_tests.txt.
- Earlier narrower run: 58 passed (6.40 s).
- Verified valid WAV bit-for-bit identical to direct mock SDK save; preserved destination on failures and tested bounded retry.
- Actual VieNeu model/SDK inference, perceptual quality, end-to-end speed, full pytest, Windows GUI/DPI and Portable Offline not verified. Validation adds some CPU/file metadata work; no speed-up asserted. The existing SDK thread budget is unchanged.
- Version and AST checks recorded before packaging.
THU MUC MA NGUON: /tmp/rc382/VNVoice
PHIEN BAN MA NGUON: 18.0.6rc382
VNVOICE DANG IMPORT: /tmp/rc382/VNVoice/src/vnvoice/__init__.py
PHIEN BAN DANG CHAY: 18.0.6rc382
KET QUA: DUNG MA NGUON VA PHIEN BAN
