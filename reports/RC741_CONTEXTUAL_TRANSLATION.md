# RC741 – Contextual Translation Engine

Baseline: RC740. Scope: Gemini contextual request preparation and shared glossary audit, not a change to HY-MT or Gemini models.

## Changes
- Mark context source/translation excerpts longer than 300 characters explicitly; instruct model not to treat them as complete utterances.
- Preserve exact same-speaker source matches until after generic examples and other optional context are trimmed. Use NFC source keys and estimate the compact serialized payload actually sent (still heuristic, not actual provider token count). Requested lines are never trimmed.
- Glossary source matching rejects embedded Latin/numeric terms, allows CJK adjacency in mixed text; target numeric terms also require boundaries. Sort longest terms by NFC length. Source matching remains case-sensitive; target matching remains case-insensitive.
- Bump Gemini context policy to rc741-context-v3. Older Gemini translation checkpoints are not automatically reused; existing project subtitles are not altered by this policy.

## Verification
59 passed in targeted regression (see rc741_regression.log); seven new cases cover source/target term boundaries, normalization, explicit truncation and budget prioritization. No additional API calls or dependencies introduced by the changes. No actual model inference, real translation corpus, complete suite, Windows/DPI or portable runtime validation. Glossary warnings are advisory, not semantic proof. No measured translation speed or quality improvement claimed.
