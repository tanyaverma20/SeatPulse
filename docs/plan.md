# Plan

The assignment suggested a 12-hour budget. The candidate reports approximately **4 hours** in total. Individual stage timings were not recorded. See [candidate reflection](../SUBMISSION.md#candidate-reflection).

| Stage | Estimated time |
|---|---:|
| Understand brief and invariants | 1h |
| Data model, auth, transactional lifecycle | 3h |
| Events, assignments, directory and CSV | 2h |
| Dashboard and UI | 2h |
| Test both roles, concurrency and browser | 2h |
| Deploy and review docs | 2h |

The generated scaffold was built in the order visible in its local Git commits: original brief, core schema and lifecycle, API and expiry worker, UI, tests, then CSV safety and status breakdown. This prioritizes business invariants before UI. Stretch features were omitted.

Follow-up implementation: first corrected archive and deletion semantics, then ran the six core tests; added an HTTP acceptance workflow and restart check, browser smoke script, CI, and a named-volume Docker configuration. The HTTP checks passed; direct Chromium navigation was blocked by the execution environment, so browser results were pending at that stage. No extra candidate hours are asserted.

## December 8 submission review

The review started from the existing Git history and the original ten-goal brief. The local Windows installation initially lacked a complete Python runtime. Python 3.12.10 was installed, then the automated suites ran against disposable databases. Chrome and Playwright exercised organizer and staff accounts. Desktop and phone screenshots informed the directory layout and navigation fixes.

The final Python run passed eleven tests, including a server restart and a four-request HTTP race after a hold expired. The browser suite checked a mixed import, a real CSV download, both roles, an appended note and the operating views at phone width. No Docker runtime was available. At that stage, public hosting and cloud recovery were outstanding. The review retained the original scope and omitted stretch features.

## Hosted handoff

The candidate subsequently verified both roles, seeded dashboard data, occupancy indicators and role-specific controls on the public Render deployment. The public Git repository contains the incremental implementation history on main. The ten numbered requirements and the hosted observations are mapped in [the submission](../SUBMISSION.md). The PostgreSQL cutover followed this initial hosted review. The Excellence cutover later verified a restore of the encrypted production backup into a temporary PostgreSQL instance.

## PostgreSQL development branch verification

Work proceeded from transaction boundaries to schema and privileges, then to the API, browser and restart checks. The local PostgreSQL run verified a seeded database, the ten-goal HTTP workflow, the expiry/refill race, six simultaneous requests for one seat, rollback of an invalid audit insert, denied history mutation and worker expiry without HTTP traffic. The application restart retained a timeline. A separate database-server restart retained a committed registration. Sixteen automated tests passed, followed by successful browser workflows on both backends. These tests used disposable databases. On Neon, all 16 checks passed across the initial run and a targeted CSV workflow rerun. The six-client race produced exactly one reservation for the last seat.

## Hosted PostgreSQL cutover

On December 8, 2026, both demo roles signed in on Render revision `394359c`. A synthetic reservation and timeline note were written over HTTPS and confirmed directly in production Neon. Both records remained accessible after Render redeployed the same revision as `dep-dcbvp040916s73e7tjdg`. The synthetic hold was cancelled afterward, leaving its audit trail intact.

## Enhancement branch scope

The branch prioritizes SmartQueue and PulsePass, then adds operational metrics and schema readiness. Verification starts with the original assignment workflow and adds concurrent promotion and redemption, role checks, desktop and mobile browser flows, and isolated recovery. The follow-up added ConflictGuard, login throttling, a targeted accessibility audit and an isolated migration rehearsal. The isolated Neon migration ran twice and preserved the seeded baseline. All ten cloud checks passed across the initial run and the targeted pass rerun. At that stage, the live release still required approval and its own backup and cutover checklist. A broader production hardening pass remains outside this release. The candidate's confirmed time estimate remains in SUBMISSION.md.

## Excellence production cutover

After release approval, the production backup was encrypted and restore-tested. The additive schema was applied and the merged revision deployed manually. See the [hosted smoke results](../SUBMISSION.md#seatpulse-excellence-production-release).

## Final reliability audit

The audit branch verified local and isolated Neon behavior and collected a bounded production read sample. After approval, the reliability release went live on December 9, 2026. The candidate reported eight physical QR checks passed on an iPhone 13 with Safari. Physical Android and screen-reader testing remain open. See the [reliability audit](reliability-audit.md) for the 29 local checks, 58 audited accessibility states and separate local and hosted timings. The candidate's confirmed time entry was preserved.
