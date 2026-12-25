# RC7 OCR Setup & Model Management
Base: RC7 Smart Subtitle Extraction. No dependency or version change.
- INSTALL_OCR.bat defaults to chi_sim+eng / fast. Flags: --language chi_sim+eng, --profile fast|best|system, --offline, --check.
- INSTALL.bat -OCR explicitly opts in to provisioning. Ordinary install does not download OCR models. Windows winget installation may require elevation; package availability and installation not tested on Windows.
- GUI Prepare OCR queues work after confirmation; select Fast or Best to provision selected languages; System checks existing installation. Recognition never downloads. Existing users default to System for compatibility.
- Models stored separately under models/tesseract/{fast,best}, verified by Tesseract initialization before atomic replacement. HTTPS verified; upstream files not pinned or checksum-verified. Existing models reused if valid.
- Explicit profiles included in OCR checkpoint identity, with selected model file size/mtime. System models still lack per-file identity. Setup checks cancellation between downloads/chunks; winget and model verification cannot be interrupted immediately.
- Tests: full suite 501 passed, 1 skipped before final worker wiring/cancel check; final targeted suite 12 passed. Real Tesseract explicit model initialization and compileall passed. Network download mocked; Windows GUI, winget, RapidOCR, portable packaging, real film benchmarks not verified. Existing roadmap unchanged.
