# RC768 – Intelligent Compression Engine

Opt-in smart compression in existing composer. Per clip, at most 2 seconds of midpoint footage normalized with existing geometry/FPS/pixel format into lossless FFV1. Encode two trials at base CRF and min(32, base+4), same codec, preset and dimensions; compare decoded SSIM against normalized reference. Accept higher CRF only for >=5% trial file savings, finite SSIM scores, candidate >=0.97 and no more than 0.005 below baseline. Clips under 0.5 s and CRF32 skip trials. Samples removed even on cancellation/error; source snapshot rechecked. Existing cycle encode/packet loop preserved. UI opt-in independent of profiles. No model/dependency additions.

## Tests
37 passed in 29.42s, 8 new cases. FFmpeg 7.1.5 Linux. Rejected testsrc2: sample savings 32.64%, baseline SSIM 0.962874, candidate 0.959732; both final MP4 400019 bytes. Accepted testsrc: sample savings 18.66%, baseline SSIM 0.998100, candidate 0.997193; 12s final MP4 279305 -> 254290 bytes (8.96% savings). Synthetic clips, not production footage. See rc768_regression.log.

## Limitations
Single bounded sample per clip, no whole-clip quality guarantee; reference already normalized (not original resolution). Extra preparation time and temporary FFV1 storage; no speed claim. No automatic codec/FPS/resolution choice, target file size, persistent sample cache, mixing, resume. Smart mode disabled by default. FFmpeg must support FFV1 and SSIM; failure aborts safely rather than silently accepting unverified quality. Windows Qt, HEVC smart mode, heterogeneous smart-mode clips, many-hour benchmark and full suite not certified. Source ZIP only.
