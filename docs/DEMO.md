# Presenter runbook

## Before the meeting

- Use a laptop or local Raspberry Pi running Python 3.11+.
- Start with a clean temporary database: `python3 run.py --db data/presentation.sqlite`.
- Open http://127.0.0.1:8765 and retain both role passwords privately.
- Confirm the readiness endpoint at http://127.0.0.1:8765/health.
- Keep the evaluation plan and automated test output available.
- No external network, real organization records, or other integrations are needed.

## Walkthrough

| Minute | Action | Visible evidence |
|---|---|---|
| 0–1 | Operator login, search inventory | Results from fictional starter records |
| 1–2 | Draft report, create follow-up task | Pending review and open task counts |
| 2–3 | Reviewer login and inspect source | Separate permissions and review controls |
| 3–4 | Approve one draft, download JSON | Approved record, audit integrity result |
| 4–5 | Discuss evaluation | Clearly defined targets and acceptance criteria |

## Explain honestly

The current demonstrator is a small general-purpose administrative application, not a deployed enterprise solution. It demonstrates a workflow and design boundaries, not production readiness, external-system integration, or measured workforce savings. The default drafter is deterministic. Optional local model inference remains a separately evaluated enhancement.
