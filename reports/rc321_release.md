# RC321 – Deep Quality & Performance (source candidate)

Baseline: RC320. Version 18.0.6rc321. No new dependencies.

## Implemented
- Segment subtype is separate from speaker attribution method. Existing SQLite projects receive an additive `subtype` column, legacy rows use the old method-based inference. Manual confirmation and speaker edits do not erase parsed type. A legacy project that has already lost subtype through manual editing cannot recover that information from method alone; reanalysis may recover it. Back up projects before migration; older versions' positional INSERT is not forward compatible.
- Chapter saves validate contiguous source offsets and exact slices before writing, protecting previously saved data against inconsistent offsets.
- Explicitly introduced non-ASCII typographic quotes may span up to three consecutive nonempty lines, with a single unambiguous closing delimiter at line end. Refuses blank lines, chapter/scene separators and competing openers. ASCII quotes and arbitrary nested multiline quotations remain unresolved by this mechanism.
- ASR contextual audit filters invalid intervals before ordering them. Existing rows are not deleted. This is a correctness fix, not a model accuracy or performance claim.

## Verification
- `reports/rc321_tests.txt`: 221 passed, selected tests, 8.06s. Includes new subtype persistence/migration, offset protection, multiline boundary tests, ASR contextual NaN interval ordering and prior selected release regressions.
- Real source Bất Bại Thăng Cấp 1.docx via application reader: 637185 characters, 5953 stored segments, 4801 nonblank turns, 2630 dialogue + 32 thought, 587 assigned dialogue/thought (22.05%); 193 system, 91 effect, 32 info, 2975 narration. RC320 and RC321 SHA256 of JSON containing (start,end,text,kind,speaker,method,review,content_type) identical: eb2d61c934a05a308744be8a5c4acf8664a4ccbdf46a24cf5747b90bb79173ef. Exact source preservation, default TTS turn text matches after whitespace removal. Source DOCX not included in distribution. No audio synthesized in this test.
- No GUI or real model verification: PySide6, ONNX Runtime, Faster-Whisper, Sherpa unavailable. No full pytest, Windows/DPI or Portable Offline verification. No new accuracy or inference speed claim. Scope is partial; existing backlog (ASR/OCR/Sherpa quality, native TTS, unified evidence solver, independently reviewed gold set, editor/preview, media/music, dynamic resource management) remains open. Local AI stays hidden. Dubbing RC282 inherited unchanged.
