# RC1066 Revision L — Author Continuity and Attribution Safety

Development checkpoint, not a production release. Base: Revision K.

- `story_subject.enrich`: one narrative speech/focus anchor may propose only its immediate quotation. No carry across a newline. Existing same-paragraph continuity is handled by the shared vetoes. This prevents the same label from spilling over into replies without evidence.
- `story_scene_ai.eligible`: unconfirmed `context-subject-tag` suggestions are eligible for semantic rechecking; manual/confirmed assignments remain protected. AI checkpoint policy v11 invalidates older policy caches.
- `story_narrative_resolution.resolve_author_runs`: recognize explicit author resumption / voice transition; bounded backwards continuation only with independent matching source anchor and no conflicting roles, intervening narrative event or explicit reply. A narrow connector-only utterance can be bridged between two matching source anchors. Results are proposals, not confirmed facts.
- No model download or runtime change. No Qwen inference or Windows GUI test was possible here.

## Benchmark against original K ZIP

Source: 637,185 characters, 5,949 segments, 2,660 ordinary dialogue/thought segments. Exact reconstruction and offsets checked in independent subprocesses. K unknown 1,807; L unknown 1,865. 63 previous names withdrawn, 5 new proposals, no direct named-to-different-named changes. The old labels are not all proven wrong. AI eligibility 2,200 to 2,379; groups 244 to 251. The existing unverified assistant reference of 89 utterances went from 53 matched / 36 unknown to 49 matched / 40 unknown. This coverage regression is explicit and the revision is not quality-certified. The duplicate source passages count as separate spans, not independent cases. The rule-based method still cannot reliably resolve implicit monologues or speakers without names.

424 targeted/regression tests passed on the development environment. Reproduce with VERIFY_RC1066.bat, then BENCHMARK_RC1066_AUTHOR_CONTINUITY.bat path-to-source.txt path-to-revision-K.zip. The benchmark writes a report with source excerpts, so keep it local if the text is private.
