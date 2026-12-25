# RC253 – Unified Speaker Classification (selective optimization)

- Exclude rows already handled by identity verification from turn recovery; final policy cannot accept turn votes for these rows, so this avoids redundant work without weakening vetoes.
- Memoize failed embedding samples within a single task, including invalid vectors and exhausted budget.
- Add final binary decision reason counts to status tooltip, excluding locked rows and respecting selected rows.
- No threshold changes, new dependencies or model downloads. Experimental cluster split remains opt-in.
- Targeted tests 56 passed; broader tests 194 passed, 1 skipped (overlapping sets). Full suite interrupted by execution timeout; see partial log. Python compileall completed.
- No actual ONNX/Sherpa or Windows GUI acceptance performed. Not a measured accuracy improvement. Full speaker-first architecture and independent short-cue classification remain outstanding.
