# RC39 — System Stability & CPU Dependency Audit

Base: RC38 Visual & Music Foundation. Windows RC38 log reports 877 passed, 6 skipped, a QTimer callback after deletion, and oversized native window requests during workspace smoke tests. The upstream ACE-Step requirements are incompatible with the installed environment as reported by the user.

## Changes
- Timeline updates use a bound Qt slot, shiboken validity guard, explicit disconnect and stop on accepted close, reconnect on reopening. Refresh and screen guard ignore closing window.
- Workspace smoke clamps requested geometry using existing native-frame fit function and available screen bounds before requesting size; captures Python Qt callback exceptions and processes deferred deletion before declaring success.
- Music dependency report separates missing packages, version/source conflicts and candidate CPU/UI/LLM/training review groups. These groups are advisory, not a validated inference-only dependency profile. All existing compatibility gates remain enforced; no package installation, downgrade or CUDA activation. AI Music displays a concise status rather than a long inline list.

## Acceptance limits
No PySide6 or Windows in build environment; native geometry and teardown must be checked on target. No ACE-Step checkpoint, CPU inference, automatic model setup or verified lite resolver. Existing INSTALL_MUSIC only fetches source and audits. No new dependencies. Full prior backlog retained.
