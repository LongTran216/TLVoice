# RC1066 Revision F — Semantic Frames

Development checkpoint based on Revision E, same RC/version. No extra model.
Inspired by semantic role labeling, not a full statistical SRL or coreference engine. `story_semantic_frames.py` parses bounded finite speech clauses, typed named objects, body-part state and coordinated predicates. Explicit postposed speech tags ending before a comma can refer to the previous quote; a new colon introduces the next quote. Unrecognized or conflicting clauses abstain. Name objects are not automatically speaker, listener, or present. Source-only facts join the existing discourse grounding ledger and AI veto; independent local role checks still apply. AI checkpoint policy v5 invalidates previous policy caches. No newly inferred label is used as evidence. Confirmed labels remain protected. Existing production confirmation gate unchanged.

## Measurement
637185 characters, 5949 segments, 2944 dialogue-kind spans, unchanged exact text and offsets. Three alternating paired runs: E (new collector disabled) median 2.909s; F 3.058s (+5.1%). E 1837 unknown, F 1808 unknown; 29 additional suggested roles, 0 changes to existing labels, 0 confirmed changes. See reports/rc1066_revision_f.json for exact source anchors and all changes, including repeated source passages. The new parser was developed against this corpus: not held-out accuracy evidence. 262 selected tests passed (21 additional parametrized cases). Actual Qwen inference, Windows GUI, peak RAM and audiobook not measured. No 100% accuracy claim.

## Usage
VERIFY_RC1066.bat
BENCHMARK_RC1066_SEMANTIC_FRAMES.bat "D:\Test\source.txt"

## Remaining work
Full cross-scene coreference and alias chains; author focalization; actual presence/event model; nested speech; semantic scene inference on an installed model; independent labeled evaluation. VnCoreNLP not installed or integrated, no general dependency parser. Do not equate proposal coverage with accuracy. The source ZIP is not a portable offline runtime release.
