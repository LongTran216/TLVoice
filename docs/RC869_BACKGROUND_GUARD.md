# RC869 – Background-Aware Boundary Guard

For otherwise eligible head and tail extensions, compare the median 20 ms AC RMS of the proposed extension against 120–200 ms of outside-VAD reference audio. Reference is clipped to source and neighbouring cue/VAD boundaries. Veto if reference median >=80 PCM units, every reference block lies within 75–125% of median, and extension median <=1.5 times reference. Vetoes remain unresolved and are counted as background_head_veto/background_tail_veto. No text changes or extra inference. These heuristic thresholds are not calibrated on real speech; a weak true extension may be rejected, and nonstationary background may pass. Missing reference does not veto. No forced alignment, Windows GUI or real model validation.

Six new synthetic cases test both edges with comparable background, quieter background and silence. Selected regression: 346 passed.
