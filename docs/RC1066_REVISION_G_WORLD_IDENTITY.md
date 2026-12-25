# RC1066 Revision G — World State & Scoped Identity

Development checkpoint from Revision F, same RC. The new source-only collector
`story_world_identity.py` extends the finite semantic frame parser to exact
scoped descriptor naming assertions and explicit named main clauses after a
bounded foreground event. It does not implement general coreference or a full
Event Calculus solver. Identity-introduction evidence is typed separately from
speaker evidence in the reader/author ledger; descriptor links require an
explicit naming assertion within 3500 characters, and abstain across recognized
scene breaks, competing naming assertions, new descriptor introductions and
known departures. Existing legacy inference is not replaced. No anonymous ID
is counted as a named speaker. Suggested labels remain unconfirmed.

The reader/author ledger now distinguishes short-lived action evidence from
last explicit presence and named location movement observations. The latter are
not proof of continued physical presence or that characters share a scene.
Recognized resets and departures clear relevant state. Quoted, hypothetical or
unparsed movement does not supply facts via the new collector. Location
observations use a bounded vocabulary; they are advisory, not a hard speaker
constraint. The AI prompt explains this distinction and the v6 checkpoint
policy invalidates old policy caches. No new model or dependency.

## Measurement
637185 source characters; 5949 segments, 2944 dialogue-kind segments. Three
alternating paired runs of an F-style ablation (G identity and location
collectors disabled, not an independent F executable) vs G: 1808 -> 1807
unknown; one new suggested speaker, La Thiên, no earlier labels changed;
source and offsets preserved. Median 3.143s vs 3.214s (+2.3%). One scoped
identity link row (already assigned in F); four distinct location observations
appear in 105 dialogue/thought audit rows, not 105 new speaker assignments.
281 selected tests passed (19 new cases). See reports/rc1066_revision_g.json
and reports/rc1066_revision_g_tests.log. This corpus informed development and
is not an independent labeled accuracy test. No actual Qwen inference,
Windows GUI, peak RAM or audiobook test. No claim of 100% accuracy.

## Usage
VERIFY_RC1066.bat
BENCHMARK_RC1066_WORLD_IDENTITY.bat "D:\Test\source.txt"

## Remaining
Coverage gain of one is insufficient for release. General anonymous identity
chains, scene transitions beyond recognized patterns, character viewpoint,
long-context semantic reasoning and independent annotation still incomplete.
Prefer testing the existing scene AI pipeline with an installed local model on
hand-annotated representative scenes before adding more narrowly tuned rules.
Source checkpoint only, not a portable offline runtime release.
