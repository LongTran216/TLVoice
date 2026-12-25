# RC672 – Intelligent Audio Quality Director

Implemented: conservative DC-offset correction on the alternate recovery view only. Requires >=200 ms, absolute DC >=0.015, non-clipped signal, AC peak >=0.002 and <= min(0.20, 0.75*abs(DC)), stable 100 ms block means, and no out-of-band dominance by existing spectral heuristic. Existing fallback is retained. No new model; no source mutation or timebase change. Recovery checkpoint epochs bumped to prevent stale alternate results.

Synthetic signal: 16,000 samples at 16 kHz, 440 Hz sine amplitude 0.008, DC +0.30. Compared prior speech-band + conservative gain with new DC-corrected gain against 3x clean tone. Prior RMS error 0.00020082746, new 0.00000002416908; prior peak 0.02630018, new 0.02399996; both 16,000 samples. This tests waveform preservation for one controlled case, not actual speech intelligibility, WER, or ASR speed. No video from user available.

70 selected tests passed (see rc672_regression.log). Python syntax checked. Windows GUI, full suite, real-media ASR benchmark not run. Noise/music separation, encoder fallback, persistent automatic acceptance and separated inference timing remain out of scope for this implementation.
