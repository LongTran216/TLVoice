# RC376 – OCR Refinement Lazy Runtime

Delay OCR runtime creation until a timing refinement window actually needs new observations. Completed checkpoint and absence of internal boundaries require no new OCR reader or frame decoding; partially cached work initializes at most one reader. Existing coarse OCR reader/cache is reused. Add reader_loaded_for_refinement telemetry. No new models or dependencies; no changes to OCR decisions, sampling, TTS, ASR or timeline.

83 selected tests passed, including 3 new tests; existing real FFmpeg timing tests passed using injected readers. Source version verified. Full suite, actual RapidOCR/Tesseract inference performance, Windows GUI/DPI and portable deployment not verified. No claim of improved cold inference speed or complete OCR/media redesign. Preview/Inspector redesign and other historical outstanding items remain.
