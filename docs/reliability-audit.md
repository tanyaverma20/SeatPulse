# Reliability audit · December 8, 2026

The candidate was tested on `feature/final-reliability-audit`. Production remained on the Excellence release during candidate verification. The final rollout and its results are recorded below.

## PulsePass and accessibility

The scanner still tries native BarcodeDetector first. Browsers without a usable QR implementation load pinned ZXing 0.23.0 from SeatPulse on demand. Camera frames remain on the device. The fallback reduces each frame to at most 640 pixels on its longest edge and decodes at most five frames per second. Manual entry stays available after denial or camera failure. Closing the dialog, leaving the page, or capturing a valid pass stops and detaches the stream. A stream granted after closure is stopped immediately. The same server redemption path enforces permissions and one-time check-in. The upstream asset and license are checked in. [ZXing library](https://github.com/zxing-js/library)

Simulated Chromium tests decoded actual QR images through the software fallback with native detection disabled. They covered permission denial, permission arriving after dialog close, an unrelated QR image, valid capture, replay rejection, and track shutdown on capture and Escape. The physical-device results are recorded separately below.

Axe-core 4.14.1 found zero WCAG-tagged violations in 56 baseline states and 58 candidate states. The suite covered both roles, 1440 px and 320 px layouts, and major pages and dialogs, with two additional 200% CSS zoom checks. It also checked the skip link, landmark and dialog names, table headers, required-field focus, visible control targets of at least 24 CSS pixels on the audited dashboard, and horizontal reflow. The browser suite checked keyboard focus restoration and a 390 px staff workflow. The camera suite checked the persistent check-in announcement in the DOM. The audit used a reduced-motion browser setting. The chart-label contrast against the darker grid line improved from 3.96:1 to 4.91:1 after darkening the label. The axe results are limited to tested states. Assistive-technology speech, OS text scaling, and broader physical-device coverage still need manual verification. [Axe-core rules](https://www.deque.com/axe/core-documentation/api-documentation/)

## Local PostgreSQL load

Windows loopback, PostgreSQL 16.2, four authenticated clients, 60 sessions and 192 fixture registrations in addition to the starter data. Baseline and candidate used separate freshly initialized databases, run sequentially. Table cells contain median, p95 and p99 in milliseconds, followed by throughput in requests per second. These are small, bounded workloads, with 500 sustained dashboard reads followed by write phases.

| Phase | Requests | Baseline median / p95 / p99 / req/s | Candidate median / p95 / p99 / req/s |
|---|---:|---:|---:|
| Dashboard reads | 500 | 188.71 / 238.71 / 287.98 / 21.27 | 93.26 / 110.79 / 142.57 / 41.89 |
| Reservation creation | 100 | 107.83 / 115.08 / 125.50 / 36.36 | 116.98 / 136.18 / 215.99 / 32.24 |
| Check-ins | 100 | 84.47 / 114.76 / 825.92 / 34.16 | 91.80 / 108.28 / 118.46 / 43.14 |
| Waitlist promotions | 12 | 92.49 / 99.63 / 99.63 / 41.23 | 98.76 / 103.48 / 103.48 / 39.57 |
| Concurrent last-seat requests | 48 | 90.95 / 120.19 / 120.81 / 36.66 | 90.25 / 113.68 / 116.70 / 37.11 |

Both runs had zero unexpected errors, zero observed PostgreSQL deadlocks, zero remaining database connections and zero idle-in-transaction connections after the workload. Exactly one request succeeded in each of 12 last-seat races. The other 36 requests received the expected capacity refusal. Candidate dashboard medians were 95.60 ms in the first half and 89.72 ms in the second half. These samples support batching dashboard queries. They show no consistent write improvement and cannot establish production saturation limits. The small-fixture EXPLAIN ANALYZE registration aggregation took 0.349 ms before and 0.192 ms after. No index was added. A separate candidate repeat measured 109.98 ms dashboard p95. The Windows app process tree used 45.29 MiB RSS at the end and accumulated 18.80 CPU seconds across the run, including setup. PostgreSQL process usage was outside that sample.

To reproduce, initialize a fresh local PostgreSQL database named `seatpulse_perf` with `schema.postgres.sql` as owner and the restricted `seatpulse_app` login. Supply that login's loopback URL privately as `SEATPULSE_PERF_DATABASE_URL`, then run `python performance_check.py`. Use `--app-root` to run a separate baseline checkout and a fresh database for each run. The harness refuses non-loopback connections and databases with existing users. Install psutil in the test environment for optional app-process resource sampling.

## Startup and hosted sample

Fresh local process to first successful health response, including seed initialization, was 1.09 s baseline and 2.15 s candidate in the paired run. A separate run measured about 1.10 s and 1.13 s respectively. The merged table-readiness probe and driver isolation configuration reduce startup and connection SQL work, but these samples do not establish a startup speedup. The QR bundle adds about 354 KiB to the image context. It is loaded only when needed, and Docker image size itself was not measured.

On the pre-release Excellence revision, the first observed HTTPS health response took 440.1 ms. Four immediately following health requests had a 167.2 ms median. Four authenticated dashboard reads had a 430.2 ms median and a 269.5–567.4 ms range. Provider sleep could not be confirmed for the first request, so this is not a verified production cold start. The sample made no application-data writes and is not a stress test. Render Free can still take about a minute to wake after inactivity, and Neon compute may also need to wake. No keep-alive or paid resources were added. [Render free service limits](https://render.com/docs/free)

## Database integrity and release gate

The local release passed 29 unit and HTTP checks across SQLite and PostgreSQL, including the complete ten-goal workflow and all four stretch features. Both existing browser regression suites passed. PostgreSQL backup restore and restart retained queue offers and pass history. The restricted role could append audit entries and could not rewrite existing history. On a separate database in the isolated Neon Free branch, three focused checks passed for scoped dashboard data, audit permissions and rollback, and metrics/readiness. Neon was not load tested.

## Production release · December 9, 2026

GitHub Actions passed for the approved head `8c098ac`. [PR #3](https://github.com/tanyaverma20/SeatPulse/pull/3) merged into main with its incremental history. Render deploy `dep-dccev6mtlv9c73csn250` is live at `d63e261a9ba5993da533164a5b2f32fa982160c4` with Auto-Deploy off. The rollback target is deploy `dep-dcc0kstg1s2s73avatvg` at `5f462c8` with the same Neon configuration. The release applied no schema changes.

### Physical phone verification

The candidate reported eight passing checks on December 9 on an iPhone 13 with Safari, using isolated synthetic data on the HTTPS preview. Safari's version was unrecorded. Physical Android remains untested.

1. Granted physical camera access.
2. Detected the QR automatically.
3. Redeemed the QR for check-in.
4. Confirmed the attendee became Checked In.
5. Confirmed the immutable timeline recorded a PulsePass check-in.
6. Rejected a second redemption.
7. Confirmed camera shutdown when closing the scanner.
8. Denied permission and completed check-in by manual entry.

### Hosted verification

Both health endpoints returned HTTP 200. Organizer and assigned staff workflows passed, including permission boundaries, capacity alert reactivation, SmartQueue promotion, PulseIQ trend and conversion metrics, and ConflictGuard room and staff overlap rejection. Chromium decoded a deployed PulsePass QR via the software fallback using a simulated media stream with native detection disabled. It stopped the track, announced check-in and rejected replay. Hosted checks also covered event and session management, registration search and status updates, notes, history, and CSV import and export. The earlier regression suite covered automatic expiry and last-seat concurrency.

A read-only Neon comparison confirmed retention of all pre-release rows across two users, six events, 16 sessions, 13 assignments, 82 registrations, 206 audit entries, four waitlist entries and one check-in pass. It compared the full pre-release audit entries and stable fields of other records. It also confirmed the new synthetic check-in and note. The test event was archived. The isolated preview was suspended after these checks.

Four authenticated HTTPS dashboard reads succeeded at a 352.4 ms median (291.0–534.4 ms), compared with 430.2 ms in the four-read pre-release sample. The small samples support only a smoke check and do not establish a production speedup or cold-start time. Render and Neon remained on free tiers. No keep-alives or paid resources were added.
