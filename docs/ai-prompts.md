# AI usage — actual initial request

## Build the project

### Prompt
The user supplied the BUSY Infotech assignment email and ZIP and requested: “I have to complete this project . Do complete it in the best outstanding unique creative sounding way possible that could help me get selected and make me stand out from rest of the candidates.”

### Output
ChatGPT inspected the original brief, created the SeatPulse scaffold, schema, HTTP API, UI, tests and draft documentation. The local Git history records generated implementation stages. Six automated core tests passed. The browser UI and hosting have not been verified end-to-end.

### Corrections
The initial generated export did not account for spreadsheet formula injection. The assistant subsequently added prefix escaping for formula-like values and added the missing per-session status breakdown. The candidate must review this change and test it independently. An initial idea to use Flask was dropped after the environment reported Flask was unavailable; the delivered project instead uses the Python standard library. No separate failed user prompt has occurred yet. Record a real subsequent prompt that produces an incorrect result, its output and your correction; do not invent one to satisfy the rubric.

Append all further prompts in order, including debugging and deployment prompts, and note what you accepted or changed.
