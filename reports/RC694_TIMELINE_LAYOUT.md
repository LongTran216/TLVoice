# RC694 – Timeline layout
- Separate editor commands from zoom/history/track controls in two rows.
- Move horizontal timeline scrollbar below selection information to prevent competition for width.
- Keep workspace timeline toggle at natural width; spare space follows controls.
- Add accessible names for transport and scrolling.
- No ASR/TTS or editing callback changes. Extra toolbar row consumes vertical space; Qt and Windows DPI unverified. Inspector and closed-loop ASR not redesigned in this release.
- Tests: 28 passed, 2 skipped; source/geometry regression, not actual Qt visual validation.
