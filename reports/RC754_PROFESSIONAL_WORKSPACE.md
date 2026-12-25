# RC754 – Professional Workspace

Base: RC753. Changes: review_workspace_dialog.py; compact selection grid and separate audition row; validated priority selection replaces unchecked safe selection button only when validator exists. Select all still includes hidden rows; select visible adds visible rows without clearing existing selections. Summary explicitly reports hidden selected count. Changing filter stops audition and clears status, focuses first visible row or clears focus if none. Hidden rows cannot be auditioned, including direct listen invocation. Apply continues to validate all checked rows. No changes to ASR or TTS, dependencies or models.

Regression: 48 passed, 2 skipped in 6.59s; 4 new mock/AST tests. PySide6 unavailable; actual Qt layout, multimedia, Windows DPI and full application regression not verified. Source ZIP only.
