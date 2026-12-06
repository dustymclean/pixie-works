# Architecture and limits

```mermaid
flowchart TD
  Browser[Local browser] --> API[Python HTTP API]
  API --> Auth[Role sessions and CSRF checks]
  Auth --> Store[(SQLite demo data)]
  Auth --> Draft[Draft generation]
  Draft --> Review[Human review queue]
  Review --> Store
  Store --> Export[Reviewed JSON export]
```

The browser UI uses local HTML/CSS/JavaScript. The API exposes only local demonstration functions. Secure deployment, identity federation, enterprise cloud migration, untrusted file parsing, production-grade access control, encrypted network transport, secrets management and external integrations are deliberately outside this prototype.

### API

All protected routes require a local session. Mutations also require the session CSRF token. JSON input is validated and size-limited.

| Route | Function |
|---|---|
| GET /health | Local health status |
| POST /api/login | Role-specific demo login |
| GET /api/dashboard | Records, drafts, tasks and counts |
| GET /api/search?q=... | Literal search |
| POST /api/documents | Add synthetic text record |
| POST /api/drafts | Create unapproved report |
| POST /api/review | Reviewer-only disposition |
| POST /api/tasks | Add follow-up task |
| POST /api/tasks/complete | Mark task done |
| GET /api/export | Reviewer-only approved-draft and audit export |
| POST /api/logout | End session |

### Threat model

The prototype assumes a single trusted local host, synthetic data and voluntary demo participants. Role-specific random credentials, CSRF checks, restricted content policy, parameterized SQL and hash-linked audit entries illustrate safeguards. A user with filesystem access can alter the database, and hash chaining alone is not cryptographic nonrepudiation or tamper-proof storage. No claim of ATO, compliance certification, production hardening or security assessment is made.
