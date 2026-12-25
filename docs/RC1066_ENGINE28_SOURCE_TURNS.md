# RC1066 – Narrative Engine 2.8: Source Turn Linking (candidate)

This revision extends the existing narrative resolution pass, not a separate model. Only pending unknown dialogue may change. Source speech completion (Nói xong, Vừa dứt lời), explicitly reported answers, local self-identification, and enumerated dialogue between independent explicit source anchors are supported. No blanket speaker inheritance across newlines. Direct witness output is separated from weak pronoun evidence. User-confirmed and competing roles are protected. The suggestions are not guaranteed correct, especially where translated narration is ambiguous.

## Verification

- `VERIFY_RC1066.bat`: 684 targeted tests passed on Linux. Windows GUI not tested.
- `BENCHMARK_RC1066_ENGINE28.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine27_Source_Descriptors_Candidate.zip" --runs 2`: benchmark against independent baseline, preserving source and row alignment. Exact witness offsets checked.
- 637185 characters, 5949 segments, 2596 dialogue/thought. 924 -> 935 named suggestions; 12 provisional unchanged; 1660 -> 1649 completely unknown. 11 named additions, no reassignment or withdrawal. 7 completion, 2 answer, 1 self-name, 1 enumeration. 26 reference matched 17 -> 18; 89 matched 56 unchanged. References are assistant-authored, not held-out independent labels.
- Offline median 3.764 -> 3.889 seconds (2 alternating runs; not stable Windows performance measurement).
- No real Qwen inference, peak inference RAM, audiobook or GUI validation. No new model needed. Candidate only, not a finished portable release. No quality claim beyond the observed corpus and reference comparisons.
