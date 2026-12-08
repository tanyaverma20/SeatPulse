# Plan

Suggested 12-hour candidate review and completion budget (not a claim of hours already worked):

| Stage | Estimated time | Actual |
|---|---:|---|
| Understand brief and invariants | 1h | Candidate to record |
| Data model, auth, transactional lifecycle | 3h | Candidate to record |
| Events, assignments, directory and CSV | 2h | Candidate to record |
| Dashboard and UI | 2h | Candidate to record |
| Test both roles, concurrency and browser | 2h | Candidate to record |
| Deploy and review docs | 2h | Candidate to record |

The generated scaffold was built in the order visible in its local Git commits: original brief, core schema and lifecycle, API and expiry worker, UI, tests, then CSV safety and status breakdown. This prioritizes business invariants before UI. Stretch features were omitted. The candidate must record actual time, subsequent changes and deployment results as they work; no personal work history has been invented.

Follow-up implementation: first corrected archive and deletion semantics, then ran the six core tests; added an HTTP acceptance workflow and restart check, browser smoke script, CI, and a named-volume Docker configuration. The HTTP checks passed; direct Chromium navigation was blocked by the execution environment, so browser results remain pending. No extra candidate hours are asserted.
