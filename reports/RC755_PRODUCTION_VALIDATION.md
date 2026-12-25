# RC755 – Production Validation

Version: 18.0.6rc755. Based on RC754.

## Changes
- Acceptance schema 8 rejects nested/hidden JUnit evidence and inconsistent aggregate counters. Six new cases.
- Updated the RC199 regression assertion from schema 7 to 8, preserving all other assertions.

## Evidence
- Initial targeted: 104 passed in 10.80s.
- Full run before test-only correction: 6125 passed, 1 failed, 12 skipped in 342.89s. Sole failure: test_acceptance_profiles_and_version expected schema 7 rather than 8.
- Recheck of RC199 and RC755: 9 passed in 0.85s.
- Final targeted RC745–755 and RC199: 77 passed in 3.65s. These counts overlap and must not be added.
- Full suite after correction has not been rerun. No claim of full regression pass on final snapshot.
- Linux/Python environment, no Windows 11 DPI, actual AI model or portable offline runtime qualification. Source release candidate only.
