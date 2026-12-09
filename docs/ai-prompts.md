# AI usage — actual initial request

## Build the project

### Prompt
The user supplied the BUSY Infotech assignment email and ZIP and requested: “I have to complete this project . Do complete it in the best outstanding unique creative sounding way possible that could help me get selected and make me stand out from rest of the candidates.”

### Output
ChatGPT inspected the original brief, created the SeatPulse scaffold, schema, HTTP API, UI, tests and draft documentation. The local Git history records generated implementation stages. Six automated core tests passed. At that stage, browser and hosted verification were still pending.

### Corrections
The initial generated export did not account for spreadsheet formula injection. The assistant subsequently added prefix escaping for formula-like values and added the missing per-session status breakdown. The candidate must review this change and test it independently. An initial idea to use Flask was dropped after the environment reported Flask was unavailable; the delivered project instead uses the Python standard library. The later submission review records further failed outputs and their corrections.


## Follow-up: complete remaining work

Actual user prompts, in order:
- “is the project completed?” — assistant identified remaining gaps, with no claim of deployment.
- “complete the remaining project” — assistant corrected session deletion and archived aggregates, added end-to-end HTTP checks, optional browser workflow and CI, and prepared a named-volume deployment option.

Verification: all six original core tests and one broad HTTP acceptance test passed. The first browser run returned `net::ERR_BLOCKED_BY_ADMINISTRATOR` on localhost; no browser success is claimed. The initial generated version incorrectly blocked deletion of populated sessions and included archived events in dashboard metrics. These actual defects were corrected in the follow-up; the HTTP test checks both. The Render configuration remains a fallback with ephemeral disk risk; Compose persistence is configured but the container runtime was not tested here. The candidate should independently review the generated output and append their actual prompts and corrections.

An eighth automated test subsequently passed, covering session editing, capacity reduction validation and multiple staff assigned to one session.

## December 8, 2026 · Submission verification

### User prompt

```text
You are a senior full-stack software engineer, QA engineer, UI/UX designer and DevOps engineer.

The current folder contains SeatPulse, my take-home hiring assignment for BUSY Infotech, with a submission deadline of December 11, 2026.

The application has already been developed. Your job is to verify, polish and prepare it for final submission.

Perform the following tasks:

**1. Assignment compliance**

- Read README.md, SUBMISSION.md and all documentation inside docs/.
- Understand all 10 mandatory assignment goals.
- Audit the entire codebase against each requirement.
- Identify and fix any missing functionality or bugs.

**2. Application testing**

- Check Python and other environment requirements.
- Start the application locally with DEMO_MODE=1.
- Run all existing automated tests.
- Install Playwright and Chromium if required.
- Perform comprehensive browser testing.
- Test both organizer and check-in staff accounts.
- Verify all 10 mandatory goals through actual application workflows.
- Test edge cases, concurrent bookings, CSV imports, authorization and database persistence.
- Fix any discovered issues and rerun tests.

**3. Outstanding UI/UX**

- Inspect every page visually.
- Make the application look like a polished, premium enterprise SaaS product rather than a generic student project.
- Improve typography, spacing, responsive layouts, visual hierarchy, dashboard analytics, empty states and feedback messages where necessary.
- Preserve all existing functionality.
- Avoid unnecessary dependencies and overengineering.

**4. Engineering quality**

- Review security, input validation, database transactions and error handling.
- Ensure there are no exposed secrets, broken links, placeholder buttons or nonfunctional features.
- Maintain clean, understandable and modular code.

**5. GitHub preparation**

- Preserve the existing Git history.
- Do not reinitialize the Git repository.
- Create meaningful incremental commits for genuine changes.
- Verify that sensitive files and local databases are excluded.
- Prepare the project for publication at [https://github.com/tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse).

**6. Deployment preparation**

- Review the Dockerfile and Render configuration.
- Ensure compatibility with free hosting.
- Investigate durable database persistence using a free hosting solution.
- Do not purchase any paid services.

**7. Documentation**

- Update all five required documentation files.
- Record this prompt and subsequent AI usage in docs/ai-prompts.md.
- Document actual technical decisions, trade-offs and test results.
- Do not fabricate time spent, test results, deployment URLs or personal contributions.
- Explain the architecture and important engineering decisions so I can confidently defend them in an interview.

Do not simply provide suggestions. Inspect the files, execute commands, make necessary changes and verify the results.

Do not rewrite the entire project unnecessarily. Respect the original assignment constraints and technology guidelines.

My objective is to submit an outstanding, reliable, creative and professionally engineered project that differentiates me from other candidates.

Begin by inspecting the existing project and running it locally. Provide a final report showing what passed, what was improved and any remaining blockers.
```

### AI-assisted changes and corrections

Codex audited the repository, ran the server and automated suites, modified the application and tests, inspected Playwright screenshots and researched free hosting. The expanded week-boundary fixture initially omitted the required history.note column and failed its first run. Adding the empty note used for status changes fixed the fixture. The first mobile directory screenshot also captured the previous dashboard because the test waited for any heading. The corrected assertion waits for the requested page title. Inspection of the correct screenshot then led to the stacked mobile directory.

The Windows sandbox initially denied localhost connections. The suites passed with loopback permission. Playwright used the installed Chrome executable. Git and MinGit installer downloads failed, so the assistant used Dulwich in the isolated QA environment to create commits in the existing repository. No application runtime dependency was added. All reported local checks were performed by the assistant. Personal candidate contributions and time remain for the candidate to document.

## Publication request

```text
Publish the completed SeatPulse project to [https://github.com/tanyaverma20/SeatPulse.git](https://github.com/tanyaverma20/SeatPulse.git).

Preserve all existing Git commits. Verify that no secrets or local databases are tracked. Push the complete project to the main branch. Update SUBMISSION.md with the actual GitHub repository URL and commit and push that update.

Verify that the public repository contains all source code, documentation and commit history.

Do not modify the application unnecessarily. Do not force-push. Report the final GitHub URL and any errors.
```

The assistant scanned the original history, found no tracked local databases or recognized secret patterns, and committed the submission link. The initial HTTPS push lacked credentials. During the subsequent documentation review, the public main ref matched local commit f9358a0.

## Hosted verification and database review

```text
Both organizer and check-in staff accounts have now been manually verified on the live SeatPulse application.

GitHub: [https://github.com/tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse)\
Live application: [https://seatpulse-demo.onrender.com](https://seatpulse-demo.onrender.com)

The deployed dashboard, seeded data, occupancy indicators and role-specific interface controls are working.

Complete the remaining submission tasks:

1. Investigate a reliable, persistent, completely free cloud database solution. Evaluate Supabase or Neon PostgreSQL compatibility with the existing SQLite implementation, including concurrency protection, transactions and immutable audit history.
2. Present the migration plan and risks before making substantial database changes. Preserve the currently working deployment.
3. Update SUBMISSION.md with the actual GitHub URL, live application URL, both demo credentials, verified hosted results and known limitations.
4. Complete and review all five required documentation files.
5. Record this prompt in the AI usage log.
6. Leave my personal reflections and actual time spent for me to complete truthfully.
7. Check all requirements against the original assignment README.

Do not purchase any services, unnecessarily redesign the UI, repeat tests without reason or fabricate verification results.

Provide a concise final report identifying any remaining submission blockers.
```

The candidate supplied the hosted verification. Codex reviewed the original brief, the local verification record, the schema, and the providers' published free-plan terms. The documentation proposes a Neon Free prototype, session-row locking, an append-only audit role and a rehearsed restore. The application and database were unchanged. The application test suites were not rerun for this documentation change.

## PostgreSQL implementation and Neon project linking

### Implementation request

```text
Implement durable cloud database persistence for SeatPulse using Neon PostgreSQL Free.

Create a separate development branch to protect the currently working production deployment.

Implement PostgreSQL compatibility while retaining all ten mandatory features, atomic last-seat reservation protection, automatic expiry, server-side authorization and immutable audit history.

Add PostgreSQL schema initialization, environment-based DATABASE_URL configuration, secure connection handling and appropriate dependencies.

Preserve SQLite as a local development option if practical.

Run all existing tests and additional PostgreSQL-specific concurrency, persistence and audit tests.

Do not merge into main until the migration is verified. Do not purchase any resources or commit database credentials.

Update the architecture, schema, decisions, deployment instructions and AI usage documentation.

Tell me the exact steps needed to connect a free Neon database and configure Render securely.
```

### Project-specific follow-up

```text
Add the connection strings for my Neon project frosty-block-61693305 in organization org-ancient-unit-27886761 to my app by following the instructions at https\://neon.com/get-started/prompt.md. Integrate this Neon PostgreSQL database into the existing SeatPulse application.

Follow these strict requirements:

- Create a separate development branch named feature/postgresql-persistence.
- Migrate the existing SQLite implementation to support PostgreSQL.
- Preserve all 10 mandatory assignment features and the existing UI.
- Ensure concurrent reservations cannot cause overbooking.
- Preserve immutable audit history, automatic expiry and capacity alert reactivation.
- Store the connection string securely using the DATABASE_URL environment variable.
- Never commit or print database credentials.
- Initialize the PostgreSQL schema and seed demo data.
- Run all 11 existing tests and additional PostgreSQL concurrency and persistence tests.
- Verify data survives application restarts.
- Update all relevant technical documentation and the AI usage log.
- Use free-tier resources only.
- Do not merge into main or modify the existing live deployment until all tests pass.

Execute the implementation rather than simply suggesting changes. Report the verified results and provide the exact remaining Render configuration steps.
```

Codex implemented and tested the dual-backend code on feature/postgresql-persistence. The first PostgreSQL HTTP run exposed a dashboard SQL syntax error; adding AS to the day alias fixed it on both databases. The final run passed all 11 existing tests and five PostgreSQL tests on a disposable PostgreSQL 16.2 server. The real browser workflows passed against both backends. A separate check restarted PostgreSQL itself and retrieved the committed registration. Owner-level mutation attempts exercised the audit trigger independently of runtime grants.

The CLI was installed and sign-in requested. The connected Neon integration initially returned “project not found” for the requested project and showed a different organization. Local test results do not establish a cloud connection. The production service and main branch were outside the implementation changes.

## Cloud verification and cutover

The candidate confirmed CLI authorization and asked Codex to verify the Singapore Free project, resume cloud testing, safely merge, configure Render and prove hosted persistence while preserving the working deployment. The follow-up asked Codex to inspect the existing checkout and resume after a usage limit, using existing resources, preserving history and keeping credentials private.

Codex verified Tanya's personal CLI account and the named Free organization and project. It tested the inherited neondb on a dedicated Neon branch. The Windows libpq system trust setting failed certificate verification, so the implementation now uses the tested public CA bundle with full hostname verification and channel binding. The first cloud and SQLite run completed 15 checks successfully. The full cloud workflow hit the test client's five-second deadline during CSV import, so the cloud HTTP test timeout was increased.

The isolated retry passed the full workflow, including CSV import and timeline retrieval after an application restart. Against Neon PostgreSQL 18.7, the separate checks also passed for last-seat concurrency, expiry and refill alerts, history permissions and rollback, and automatic worker expiry. An owner connection verified that the audit trigger rejects update, delete and truncate. The initial retry was rejected by automatic review as a possible production mutation. A read-only branch inventory established the separate verification target, and the approved retry constrained the operation to that branch and endpoint. The existing Render health endpoint responded successfully. GitHub refused the push preflight without write credentials.

After the cloud tests passed, Codex initialized the existing empty production neondb, seeded nine demo registrations, verified the restricted role and saved its URL locally in the ignored .env.runtime file. At that point, the hosted cutover and restart check were still pending.

After the GitHub connection was restored, Codex published the verified tree and merged it through pull request #1. Codex staged only the restricted database variable with deployment disabled, manually deployed the merged revision and verified both roles. A fresh hosted instance returned the same synthetic reservation and note after redeployment. The test hold was cancelled and the audit trail retained. No credentials were included in the published diff.

## Final submission documentation

```text
Finalize the SeatPulse submission documentation without making any unnecessary application changes.

### 1. Update the time-spent entry

In the Candidate reflection section of SUBMISSION.md, add the following answer:

"I spent approximately 4 hours on this assignment. A significant part of my time went into testing the registration workflows, resolving deployment issues and moving from SQLite to PostgreSQL after identifying the limitations of free hosting. I also spent time understanding the implementation, reviewing AI-assisted changes and documenting the decisions made throughout the project."

### 2. Update the final testing results

Ensure the documentation accurately reflects the latest verified results:

- All 10 mandatory assignment requirements implemented.
- All 16 automated checks passed across the initial run and targeted rerun.
- Desktop and mobile browser testing completed.
- Both organizer and staff accounts verified on the live application.
- Exactly one of six concurrent clients successfully claimed the last available seat.
- PostgreSQL audit history protection verified.
- Persistent cloud storage using Neon PostgreSQL verified after Render redeployment.
- Free-tier hosting with no paid resources purchased.

### 3. Final documentation review

Review SUBMISSION.md and all five mandatory documentation files for consistency, accuracy and completeness.

Keep the writing natural, concise, professional and specific to the actual project. Avoid generic AI-style expressions, unnecessary buzzwords, exaggerated claims and repetitive explanations.

Ensure outdated references to SQLite being the production database are corrected. Preserve the historical engineering decisions and genuine AI usage disclosures.

Do not fabricate testing results, personal contributions or time spent.

### 4. GitHub publication

- Preserve the existing Git history.
- Record this prompt in docs/ai-prompts.md.
- Commit the final documentation changes with a meaningful commit message.
- Push the changes to main.
- Verify that the updated files are publicly accessible.

GitHub: [https://github.com/tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse)

Live application: [https://seatpulse-demo.onrender.com](https://seatpulse-demo.onrender.com)

Do not modify the working application, change database settings or trigger an unnecessary redeployment.

Provide a concise final submission-readiness report identifying any remaining issues. The objective is to make the submission complete, genuine, technically sound and professionally presented.
```

The candidate supplied the time estimate and reflection. Codex incorporated the statement as written, reconciled the six files with the recorded tests and deployment, and published a documentation-only update.

## Enhancement request

```text
Act as a principal full-stack engineer, product designer, database architect, security engineer and QA lead.

Upgrade my existing SeatPulse project into an outstanding, distinctive, professionally engineered enterprise SaaS application for the BUSY Infotech hiring assignment.

GitHub: https://github.com/tanyaverma20/SeatPulse

Live application: https://seatpulse-demo.onrender.com

The current application already satisfies all 10 mandatory assignment goals, has passed 16 automated checks, and uses persistent Neon PostgreSQL with verified Render deployment.

My objective is to maximize assignment compliance, backend engineering, database architecture, technical complexity, testing, documentation, deployment quality, UI/UX, creativity and concept uniqueness.

**NON-NEGOTIABLE RULES**

- Create a separate feature/seatpulse-excellence branch.
- Preserve the existing working production deployment.
- Never remove or compromise any of the 10 mandatory requirements.
- Preserve existing Git history.
- Use free-tier resources only.
- Never expose credentials.
- Do not fabricate metrics, test results, personal contributions or time spent.
- Avoid unnecessary dependencies and overengineering.
- Prioritize correctness over feature quantity.
- Do not merge into main until the upgrades have been verified.

**PHASE 1 — SMARTQUEUE**

Implement a transaction-safe automated waitlist.

- Allow attendees to join the waitlist for full sessions.
- Prevent duplicate waitlist entries.
- Maintain deterministic queue ordering.
- Automatically offer available seats when reservations expire or are cancelled.
- Prevent race conditions during seat allocation.
- Provide organizer visibility into queue position and history.
- Enforce role-based authorization.
- Test simultaneous cancellation, expiry and reservation requests.

**PHASE 2 — PULSEPASS**

Implement secure QR-based attendee check-in.

- Generate unique, non-guessable QR passes.
- Support scanning through compatible browser cameras where available.
- Include a manual fallback.
- Reject invalid, cancelled, expired and duplicate check-ins.
- Enforce session assignment and authorization.
- Preserve immutable audit history.
- Provide a smooth mobile check-in experience.

**PHASE 3 — PULSEIQ**

Build an operational intelligence dashboard.

Include genuinely calculated metrics for:

- Seat utilization.
- Attendance conversion.
- Reservation expiry rate.
- Seats recovered.
- Waitlist conversion.
- Session demand.
- Cancellation trends.
- Check-in activity.

Create useful rule-based operational insights based on actual application data. Do not represent these as AI predictions unless a real validated prediction system exists.

**PHASE 4 — CONFLICTGUARD**

Implement schedule conflict detection for overlapping room bookings and staff assignments.

Provide understandable warnings and appropriate server-side validation.

**PHASE 5 — PREMIUM UI/UX**

Polish SeatPulse into a cohesive, original enterprise SaaS interface.

Improve:

- Visual hierarchy.
- Typography.
- Dashboard layouts.
- Consistent spacing.
- Responsive navigation.
- Accessible color contrast.
- Keyboard navigation.
- Loading indicators.
- Empty states.
- Error messages.
- Search and filter interactions.
- Confirmation dialogs.
- Mobile workflows.

Maintain the existing SeatPulse branding and use the tagline "Every Seat Counts."

Use restrained visual design rather than excessive gradients, animations or decorative elements.

**PHASE 6 — BACKEND AND DATABASE EXCELLENCE**

Audit the current backend and improve meaningful weaknesses.

Review:

- Transaction isolation.
- Concurrent reservation handling.
- Deadlock prevention and recovery.
- Input validation.
- Session security.
- Login rate limiting.
- Structured logging.
- Database permissions.
- SQL injection protection.
- Query performance.
- Database indexes.
- Audit integrity.
- Connection management.

Use PostgreSQL query analysis where appropriate and document measured findings.

**PHASE 7 — TESTING AND RELIABILITY**

Run the complete existing regression suite.

Add automated tests covering every new feature, including:

- Concurrent waitlist promotion.
- Duplicate QR check-ins.
- Invalid QR passes.
- Schedule conflicts.
- Unauthorized actions.
- Database restart and application restart persistence.
- Backup and restoration using an isolated database.
- Rate limiting.
- Mobile and desktop workflows.
- Accessibility.

Perform controlled load testing within free-tier limits. Report actual measured results, test conditions and limitations.

Do not run destructive tests against the production database.

**PHASE 8 — DEPLOYMENT QUALITY**

Review Docker, Render and Neon configurations.

Implement or verify:

- Application health endpoint.
- Database readiness checks.
- Safe error reporting.
- Deployment rollback procedure.
- Persistent database recovery.
- Secure environment variables.
- CI regression testing.

Preserve the existing free hosting setup. Do not purchase services or use artificial keep-alive mechanisms to circumvent hosting limits.

**PHASE 9 — DOCUMENTATION**

Preserve the original assignment README.

Create a separate professional product overview and reviewer walkthrough containing:

- Product vision.
- Key differentiators.
- Architecture diagram.
- Database relationship diagram.
- Screenshots of actual application pages.
- Demo credentials.
- Setup instructions.
- Feature walkthrough.
- Verified testing evidence.
- Security considerations.
- Known limitations.
- Deployment and rollback instructions.

Update SUBMISSION.md and all five mandatory documentation files.

Record this prompt and subsequent AI-assisted development in docs/ai-prompts.md.

Update the actual time-spent reflection only using time I confirm.

**PHASE 10 — FINAL RELEASE**

Audit every original assignment requirement against the upgraded implementation.

Evaluate every new feature for correctness, usefulness and maintainability.

Remove unfinished features rather than shipping broken functionality.

Commit genuine incremental improvements.

Only after successful verification, prepare the branch for merge and deployment approval.

Provide a final report showing:

1. Features implemented.
2. Actual test results.
3. Performance measurements.
4. Security improvements.
5. Screenshots.
6. Remaining limitations.
7. Deployment readiness.

Do not merely provide a plan. Inspect the current project and implement the highest-value improvements.

Prioritize SmartQueue and PulsePass first. Complete the remaining phases only if they can be implemented and verified safely within the assignment deadline.
```

Codex implemented SmartQueue, PulsePass, PulseIQ and schema readiness on a separate branch. The verification record distinguishes the local enhancement build from the previously verified production deployment.

The first isolated backup run passed schema restoration but the load harness called an instance method on the test class. Codex fixed the harness and reran verification. The final run passed 22 automated tests and both browser suites, restored the logical backup, and verified the queue and pass history again after a PostgreSQL restart. The branch-specific guide records the measured local workload and its limits.

## Release-readiness follow-up

```text
Continue the existing feature/seatpulse-excellence branch.

SmartQueue, PulsePass and PulseIQ are implemented, and 22 automated checks have passed. Preserve these improvements.

Complete the remaining high-value tasks:

1. Implement ConflictGuard with server-side room and staff scheduling conflict detection.
2. Implement appropriate login rate limiting and test its behavior.
3. Perform an accessibility audit covering keyboard navigation, focus management, contrast, accessible labels and mobile workflows.
4. Refine the interface where necessary, without unnecessary redesign.
5. Verify the additive PostgreSQL schema migration against an isolated Neon database using the restricted runtime role.
6. Run regression tests for all ten mandatory goals and all new stretch features.
7. Review backup, migration and rollback procedures.
8. Update PRODUCT.md, SUBMISSION.md and the required documentation with genuine results and limitations.
9. Record this prompt in the AI usage log.
10. Publish the verified changes to the feature branch and prepare a pull request into main.

Do not alter the live deployment until the migration and release procedure have been verified. Do not purchase resources, expose credentials, fabricate test results or modify actual time spent without my confirmation.

If physical-camera testing requires my participation, provide exact manual verification steps.

Prioritize finishing the release safely over adding more features. Provide a concise final release-readiness report.
```

Codex implemented transactional schedule validation, sign-in throttling and focused keyboard and labeling improvements. The local run passed 27 checks and both browser suites. The candidate's previously confirmed time entry was retained.

The initial cloud regression found that the old demo seed assigned a staff member to three overlapping sessions. ConflictGuard correctly refused a test that tried to re-add one of those assignments. Codex moved the PulsePass test to a dedicated session to isolate pass authorization from scheduling validation. Existing schedules were preserved by the additive migration. The targeted PulsePass rerun passed on the isolated Neon database, bringing cloud verification to ten passing checks across the two runs.

## Approved Excellence production release

```text
Approve the SeatPulse Excellence release and complete the final production deployment safely.

Pull request: [https://github.com/tanyaverma20/SeatPulse/pull/2](https://github.com/tanyaverma20/SeatPulse/pull/2)

The enhancement branch has passed 27 local checks, 10 isolated Neon checks and GitHub Actions verification.

Perform the following in order:

1. Verify the current production revision, database configuration and rollback procedure.
2. Ensure automatic deployment remains disabled.
3. Create and verify a secure production database backup before applying changes.
4. Apply the tested additive PostgreSQL schema using the authorized schema owner. Preserve existing records and restricted runtime permissions.
5. Mark PR #2 ready for review and merge it into main, preserving incremental Git history.
6. Deploy the merged revision to the existing free Render service.
7. Verify /health and /ready.
8. Perform hosted smoke tests for both user roles, SmartQueue, PulsePass manual entry, PulseIQ, ConflictGuard and the original mandatory workflows.
9. Verify that database records remain intact after deployment.
10. Provide instructions for me to perform the physical-camera QR check using my phone.
11. Update SUBMISSION.md, PRODUCT.md and relevant documentation with actual production verification results.
12. Record this prompt in the AI usage log and publish the final documentation.

Do not purchase resources, expose credentials, delete existing records or fabricate test results. If a critical release check fails, stop and follow the documented rollback procedure.

Do not introduce any additional features. Preserve the verified application and complete the release efficiently.
```

Codex verified CI and the Render rollback target, encrypted and restore-checked a production snapshot, applied the additive schema, merged PR #2 and deployed manually. The first smoke attempt stopped at a missing import in the local harness. Codex fixed it, archived the synthetic setup event and completed the hosted checks. Production evidence and the remaining phone-camera check are recorded in the submission and product guide.

## Final documentation consistency review

```text
Perform a final documentation-only consistency review.

Update the candidate reflections in SUBMISSION.md to reflect the completed SmartQueue implementation and successful backup restoration.

For another 12 hours, focus on sustained-load testing, external waitlist notifications, broader accessibility verification and multi-device QR compatibility.

For the least satisfactory aspect, discuss free-tier cold starts and dependence on browser support for physical-camera QR scanning.

Preserve the actual time entry unless I confirm additional time spent. Update outdated hosting limitations, include the latest 27 local and 10 isolated Neon checks, and record this prompt in the AI usage log.

Commit and push documentation changes only. Do not modify the application or redeploy it.
```

Codex updated the candidate reflections and reconciled the verification and hosting notes with the recorded release evidence. The confirmed time entry was preserved.

## Reliability, accessibility and performance audit

```text
Perform the final SeatPulse Reliability, Accessibility and Production Performance Audit.

The existing SeatPulse Excellence application is live, with all 10 mandatory requirements, four advanced features, 27 local automated checks and 10 isolated Neon checks already verified.

GitHub: [https://github.com/tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse)\
Live application: [https://seatpulse-demo.onrender.com](https://seatpulse-demo.onrender.com)

Create a separate branch named feature/final-reliability-audit. Preserve the working production release.

**PHASE 1 — QR compatibility**

- Review the existing PulsePass camera implementation.
- Improve compatibility across supported mobile browsers, including those without native BarcodeDetector support, using a maintained QR decoding fallback if appropriate.
- Preserve manual code entry.
- Test permission denial, invalid QR codes, duplicate redemption, camera initialization and camera shutdown.
- Perform automated camera simulation where supported.
- Clearly distinguish simulated camera testing from actual physical-device verification.
- Provide exact instructions for physical phone-camera testing.

**PHASE 2 — Comprehensive accessibility audit**

Target WCAG 2.2 AA.

- Run axe-core accessibility checks on every major page and dialog for both roles.
- Audit desktop and mobile layouts.
- Verify keyboard-only navigation, focus visibility, focus restoration, accessible names, semantic landmarks, table headers, form validation, screen-reader announcements and color contrast.
- Check text resizing, responsive reflow, reduced-motion preferences and touch target sizes.
- Fix verified accessibility violations.
- Report remaining limitations instead of claiming complete WCAG compliance without sufficient evidence.

**PHASE 3 — Performance and sustained-load testing**

- Create a reproducible performance testing script.
- Test sustained dashboard reads, registration creation, check-ins, waitlist promotions and concurrent last-seat reservations against an isolated representative environment.
- Measure median latency, p95, p99, throughput, error rates and resource utilization where available.
- Check for database connection leaks, deadlocks and performance degradation.
- Inspect PostgreSQL query plans and improve indexes only where measurements justify changes.
- Perform a small, bounded hosted smoke workload within provider limits.
- Do not stress-test the shared production database or disrupt the live demo.
- Distinguish local, isolated cloud and production measurements.

**PHASE 4 — Cold-start optimization**

- Measure actual cold-start and warm-response times.
- Review application initialization, Docker image size, dependency loading and database connection startup.
- Optimize unnecessary startup work.
- Provide a clear cold-start message in reviewer documentation.
- Investigate legitimate free hosting alternatives only if they provide demonstrably better reliability without introducing migration risks.
- Do not use artificial keep-alive requests to circumvent provider restrictions.
- Do not purchase resources.

**PHASE 5 — Final regression verification**

- Rerun all existing mandatory and stretch-feature tests.
- Add tests for every meaningful correction.
- Verify SmartQueue, PulsePass, PulseIQ and ConflictGuard.
- Verify database integrity, restricted runtime permissions and immutable audit history.
- Preserve the realistic synthetic demo dataset.

**PHASE 6 — Final release and documentation**

- Update PRODUCT.md, SUBMISSION.md and relevant mandatory documentation.
- Record this prompt and actual AI usage.
- Report measured before-and-after results.
- Preserve genuine Git history and confirmed personal time entries.
- Prepare a pull request after all regression checks pass.
- Deploy only after release verification and approval.
- Verify the live application following deployment.

Do not add unrelated features, unnecessarily redesign the UI, expose credentials or fabricate test results.

Execute the audit and implement justified improvements rather than simply providing recommendations.

The final report must distinguish completed improvements, independently verified results, manual tests still required and unavoidable free-tier limitations.
```

Codex implemented a same-origin QR fallback and tested camera lifecycle behavior with synthetic frames in Chromium. It ran the axe suite across both roles, reduced dashboard database round trips, and measured baseline and candidate workloads in disposable PostgreSQL databases. The production check used a short read-only application sample and did not alter the demo dataset.

The first Windows resource probe measured the virtual-environment launcher alone. Codex changed it to sample the process tree and repeated the candidate workload. Production cold-start state could not be confirmed, so the first observed HTTPS timing was recorded without a cold-start claim.

## Final reliability release — December 9, 2026

The candidate approved merging and deploying PR #3 and reported eight successful physical-camera checks on iPhone 13 Safari on the isolated HTTPS preview. Safari's version was unrecorded and the candidate asked that physical Android testing not be claimed. The prompt asked to preserve the existing Neon records, audit history, Auto-Deploy setting and confirmed time entry, verify production and measure a bounded workload, publish the release results and remove the temporary preview after verification.

Codex checked the approved head and CI, captured an encrypted read-only Neon baseline, merged PR #3, deployed its exact merge revision and ran hosted checks using synthetic records and a simulated Chromium camera. It compared existing Neon records, sampled four authenticated dashboard reads, suspended the preview and prepared the release documentation. The candidate performed and reported the physical-device checks.

## Final candidate reflections and submission consistency

The candidate supplied replacement answers for all three reflection questions, kept the confirmed four-hour entry and asked for a documentation-only consistency pass. The prompt asked to preserve historical results, links and formatting and to accurately represent 29 local automated checks, 58 audited accessibility states, eight iPhone 13 Safari checks and the measured dashboard results. It also requested a commit to main titled `docs: finalize candidate reflections and submission consistency`, verification of public access and a clean working tree, and no changes to the application, database or deployment.

Codex inserted the candidate's supplied wording, checked it against the release evidence, and updated stale descriptions of the release and remaining tests. The candidate supplied the personal reflections and reported the physical-device results.

## README reviewer overview

The candidate asked for a concise project introduction above the verbatim BUSY Infotech assignment brief, with demo access, the technology stack, all ten goals, the four feature highlights, existing screenshots, setup links, and verified reliability, accessibility, iPhone Safari and performance results. The prompt asked to verify links and screenshots, note free-tier and testing limits, record the work here, and publish only documentation without redeploying.

Codex checked the published release evidence and calculated the percentage changes from the paired local PostgreSQL dashboard measurements. It reused the existing screenshots and preserved the original assignment text.
