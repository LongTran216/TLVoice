# RC296 – Deep Narrative Intelligence

Targeted fix for user screenshot: compound same-subject speech modifiers and explicit internal thought tags on either side of quotations, including line breaks. Preserve original text, manual confirmations, background worker and paging from RC295. New suggestions remain unconfirmed; ambiguous subject, negation, and conflicting tags remain unresolved in covered cases. UI labels distinguish compound action and internal thought; no change to audio synthesis or dubbing algorithm.

Verification: 106 targeted regression tests passed, including 11 new tests. No real Windows GUI, full regression, real AI model or Portable build validation performed. Rule-based offline parser, not an LLM; broader scene tracking, character coreference, general accuracy validation, pipeline consolidation, ASR/OCR/Sherpa/TTS outstanding. Version and portable naming synchronized. No new dependency.
