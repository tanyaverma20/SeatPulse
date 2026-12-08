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

Follow-up implementation: first corrected archive and deletion semantics, then ran the six core tests; added an HTTP acceptance workflow and restart check, browser smoke script, CI, and a named-volume Docker configuration. The HTTP checks passed; direct Chromium navigation was blocked by the execution environment, so browser results were pending at that stage. No extra candidate hours are asserted.

## December 8 submission review

The review started from the existing Git history and the original ten-goal brief. The local Windows installation initially lacked a complete Python runtime. Python 3.12.10 was installed, then the automated suites ran against disposable databases. Chrome and Playwright exercised organizer and staff accounts. Desktop and phone screenshots informed the directory layout and navigation fixes.

The final Python run passed eleven tests, including a server restart and a four-request HTTP race after a hold expired. The browser suite checked a mixed import, a real CSV download, both roles, an appended note and the operating views at phone width. No Docker runtime was available. At that stage, public hosting and cloud recovery were outstanding. The review retained the original scope and omitted stretch features. Personal elapsed effort was not recorded.

## Hosted handoff

The candidate subsequently verified both roles, seeded dashboard data, occupancy indicators and role-specific controls on the public Render deployment. The public Git repository contains the incremental implementation history on main. The ten numbered requirements and the hosted observations are mapped in [the submission](../SUBMISSION.md). The database proposal was deferred so the verified deployment remains available for assessment. A cloud backup and restore exercise is still outstanding. Actual hours and personal reflections are reserved for the candidate.

## PostgreSQL development branch verification

Work proceeded from transaction boundaries to schema and privileges, then to the API, browser and restart checks. The local PostgreSQL run verified a seeded database, the ten-goal HTTP workflow, the expiry/refill race, six simultaneous requests for one seat, rollback of an invalid audit insert, denied history mutation and worker expiry without HTTP traffic. The application restart retained a timeline. A separate database-server restart retained a committed registration. Sixteen automated tests passed, followed by successful browser workflows on both backends. These tests used disposable databases. Cloud verification requires access to the requested Neon organization and a separate Render preview.

## Hosted PostgreSQL cutover

On December 8, 2026, both demo roles signed in on Render revision `394359c`. A synthetic reservation and timeline note were written over HTTPS and confirmed directly in production Neon. Both records remained accessible after Render redeployed the same revision as `dep-dcbvp040916s73e7tjdg`. The synthetic hold was cancelled afterward, leaving its audit trail intact.
