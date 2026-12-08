# AI usage — actual initial request

## Build the project

### Prompt
The user supplied the BUSY Infotech assignment email and ZIP and requested: “I have to complete this project . Do complete it in the best outstanding unique creative sounding way possible that could help me get selected and make me stand out from rest of the candidates.”

### Output
ChatGPT inspected the original brief, created the SeatPulse scaffold, schema, HTTP API, UI, tests and draft documentation. The local Git history records generated implementation stages. Six automated core tests passed. The browser UI and hosting have not been verified end-to-end.

### Corrections
The initial generated export did not account for spreadsheet formula injection. The assistant subsequently added prefix escaping for formula-like values and added the missing per-session status breakdown. The candidate must review this change and test it independently. An initial idea to use Flask was dropped after the environment reported Flask was unavailable; the delivered project instead uses the Python standard library. No separate failed user prompt has occurred yet. Record a real subsequent prompt that produces an incorrect result, its output and your correction; do not invent one to satisfy the rubric.

Append all further prompts in order, including debugging and deployment prompts, and note what you accepted or changed.

## Follow-up: complete remaining work

Actual user prompts, in order:
- “is the project completed?” — assistant identified remaining gaps, with no claim of deployment.
- “complete the remaining project” — assistant corrected session deletion and archived aggregates, added end-to-end HTTP checks, optional browser workflow and CI, and prepared a named-volume deployment option.

Verification: all six original core tests and one broad HTTP acceptance test passed. The first browser run returned `net::ERR_BLOCKED_BY_ADMINISTRATOR` on localhost; no browser success is claimed. The initial generated version incorrectly blocked deletion of populated sessions and included archived events in dashboard metrics. These actual defects were corrected in the follow-up; the HTTP test checks both. The Render configuration remains a fallback with ephemeral disk risk; Compose persistence is configured but the container runtime was not tested here. The candidate should independently review the generated output and append their actual prompts and corrections.

An eighth automated test subsequently passed, covering session editing, capacity reduction validation and multiple staff assigned to one session.
