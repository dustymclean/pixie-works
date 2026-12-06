# Pixie WORKS
**Modular Enterprise IT & Administrative Automation — demonstrable prototype v0.1.0**

A lightweight, self-contained administrative lab for evaluating modular digital records, document search, human-reviewed draft reports, and workflow traceability using exclusively fictional records.

> **Prototype only.** Not accredited, authorized to operate, certified, or affiliated with an agency. Do not connect to production systems or enter real personnel, operational, controlled, classified, or otherwise sensitive data. This repository does not implement combat, surveillance, intelligence, tactical communications, targeting, autonomous decisions or live integrations.

## Quick start (Python 3.11+)

No Python dependency installation, API keys, or internet connection required for the baseline.

```bash
python3 run.py
```

Open **http://127.0.0.1:8765**. The server prints separate temporary operator and reviewer passwords. Use the operator to ingest and search synthetic records, create tasks and generate a draft; use the reviewer to approve or reject and export approved work. The SQLite database persists on the host.

## What works today

| Capability | Demonstration |
|---|---|
| Records | Four seeded synthetic documents, manual text intake, persistent SQLite, literal search |
| Drafting | Source-linked extractive baseline; opt-in local Ollama generation, always untrusted |
| Human approval | Distinct operator/reviewer sessions; only reviewer can approve/reject |
| Workflow | Open/complete tasks with assigned role labels |
| Audit | Append-only application events linked by SHA-256, verification on export; not immutable storage |
| Interoperability | Documented JSON endpoints, reviewer-only export |
| Portability | Standard Python runtime and container packaging; Raspberry Pi compatible in principle, not device-tested |

## Three-minute walkthrough

1. Start the app locally; enter the operator role.
2. Search **inventory**; open the fictional inventory record and click **Generate review draft**.
3. Create a synthetic follow-up task; mark it complete.
4. Sign out. Sign in with the separately generated reviewer password.
5. Review the source and approve the pending draft; inspect the audit log.
6. Download the reviewed JSON export; observe the audit integrity field.

See [demo runbook](docs/DEMO.md), [evaluation plan](docs/EVALUATION.md), and [architecture and limits](docs/ARCHITECTURE.md).

## Optional local model

If a local Ollama server and an already-installed model are available on the same machine, enable it explicitly:

```bash
PIXIE_OLLAMA_MODEL=your-installed-model python3 run.py
```

Only fictional records should be supplied. This uses the fixed local loopback endpoint and falls back to the extractive baseline if inference is unavailable. It never acts on model output; reviewers remain responsible for checking facts. The baseline works without Ollama. Real-model output quality has not been validated.

## Container (optional)

```bash
docker build -t pixie-works .
export PIXIE_OPERATOR_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(16))')"
export PIXIE_REVIEWER_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(16))')"
docker run --rm -p 127.0.0.1:8765:8765 \
  -e PIXIE_OPERATOR_PASSWORD -e PIXIE_REVIEWER_PASSWORD pixie-works
```

Use the two environment values to sign in. For persistent storage, mount a writable data directory owned by UID 10001. The container is intended only for an isolated local lab. Container packaging and ARM/Raspberry Pi compatibility are proposed, not verified on physical hardware.

## Verification

```bash
python3 -m unittest discover -s tests -v
```

The suite runs a local HTTP server against a temporary database and checks authentication, separate role credentials, input validation, CSRF protection, persistence, search, draft review, export restrictions, audit verification and logout.

## Evaluation targets, not performance claims

The proposed study targets 25% lower task time, 20% less manual re-entry and at least 90% acceptance test completion. The last target is distinct from the automated engineering tests; no actual human-study outcome has been measured.

## License

No open-source license is granted at this stage. No third-party agency branding or endorsement.
