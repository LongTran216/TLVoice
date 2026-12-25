# RC30 advanced panel hotfix

Rebuild primary and advanced QFormLayouts independently; no widget migration, takeAt or deferred label deletion in ASR panel. Explicit parent ownership and one bound toggle slot. Workspace verifier now clicks advanced panel repeatedly for three models at three resolutions and checks visibility, arrow, glossary preservation and horizontal overflow.

Suspected layout lifetime issue; no Windows crash trace supplied. Qt runtime unavailable locally, so Windows crash fix not confirmed. No new dependencies.
