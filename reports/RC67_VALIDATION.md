# RC67 validation

Base: RC66. Scope: removal of local translation and compact video design/audio/subtitle settings. No new dependency.

Selected regression run: 61 passed in 1.03s. Includes removal, legacy batch validation, RC56 batch, RC64–66 emotions/QC, RC31–32 recognition layout static checks, RC28 install and RC7 reliability. Python syntax compilation passed. Full suite (1338 collected) timed out after >80%; one static assertion about explicit language selector enabling was fixed and passed on rerun. Full suite remains unverified. No PySide6 installed; no real Windows GUI/DPI, model inference, PowerShell execution or portable build validated. Tests specifically for the removed engine were retired; historical reports retained. Packaging changes after test run require Windows verification.

No automatic deletion on existing installations. New source ZIP contains no AI models. Portable scripts exclude retired dedicated folders, not shared caches or third-party assets. Batch auto-translation removed rather than adding network calls without consent; manually prepare translated SRT next to each video. Existing completed batch outputs retained by existing logic. Automatic TTS recovery into final audio, final mixed audio QC, duration-aware translation, batch/API emotions, multi-model scheduler and full responsive DPI acceptance remain open.
