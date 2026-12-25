# RC774 Intelligent Vertical Video

Shared frame filter adds manual start/end anchoring (left/top and right/bottom), and blurred background with foreground contain. Background is cropped and downscaled to roughly 1/8 each dimension before blur and scaled back; no AI inference. Existing center and black pad remain. Both composer and dubbing dropdowns expose options; sample/export reuse existing pipeline. The same configuration applies to mixer and autonomous render via existing frame_fit. No live transformed preview or automatic tracking added. No dependencies changed.

Tests: see rc774_regression.log. Synthetic red/blue frames validate crop direction, FFmpeg renders validate blur in composer, dubbing, and subtitle preview. Extended regression timed out without final result; Windows/PySide6 and CPU/disk/quality benchmarks on long real footage remain pending. Blur may increase encoding cost and size compared with black bars. No automatic FPS/bitrate, safe-area or tracking implemented.
