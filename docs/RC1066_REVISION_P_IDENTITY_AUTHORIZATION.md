# RC1066 Revision P — Scoped Identity Authorization

Based on Revision O. The offline parser is unchanged. This revision opens an AI review route for an unknown speaker whose full name is outside the local prompt. It does not merge character identities or establish a verified real name.

## Evidence contract
- Gather repeated kinship/title vocatives (two distinct dialogue rows) in a bounded 18,000-character neighborhood. The two final words must uniquely match a full name in the independent index; the full spelling must occur in narration. This is a candidate, not proof of identity.
- Reject recognized scene transitions, competing descriptor introductions and departures between the local evidence and the address witnesses. Such markers are incomplete, not a general presence model.
- Supply exact raw excerpts with offsets, including the full-name source sentence and context around the address witnesses. Do not put the retrieved name into the general candidate list or global alias dictionary.
- Both model passes must independently return the same name, exact local anonymous speech tag, and the three identity witness citations. A candidate without an independent direct owner anchor cannot pass the new path. Existing names and user-confirmed roles are excluded from this new retrieval path. Existing named-role review semantics are unchanged.
- Source evidence and hypotheses stay separate. A successful result is **suggested**, never user-confirmed. Details of both passes are returned in scene-review stats and the evidence is stored as an unconfirmed hypothesis when chronological SQLite history is enabled. The policy key is updated to v15.

## Verification
`VERIFY_RC1066.bat` runs the previous 476 and 19 new regression tests. The independent ZIP benchmark compares O with P using the same source and assistant-authored 89-label reference. Positive provider replay deliberately supplies labels; negative replay tries retrieved names known to disagree with reference labels. Neither measures model comprehension or corpus accuracy.

`BENCHMARK_RC1066_IDENTITY_AUTHORIZATION.bat source.txt baseline_O.zip [reference.json]`

The measured 8K replay opens a candidate path for all 13 previously blocked labels; only three have independently recognized direct ownership anchors. 25/35 unresolved reference labels pass scripted review compared with 22/35 in O. Nine intentionally wrong retrieved candidates are rejected. The offline result remains 1,860 unknown. See JSON summary. No Qwen/GGUF, Windows GUI, peak RAM, or real token-fit/quality benchmark was available. Additional prompt evidence may cause more context splits. No model download changes.

Next: independently validate real Qwen and improve contextual ownership rather than relaxing the direct-evidence guard solely to increase acceptance. Identity based on repeated vocatives can still be incorrect; manual review remains mandatory.
