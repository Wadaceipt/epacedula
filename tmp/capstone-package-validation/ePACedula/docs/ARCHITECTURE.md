# System Architecture

## Design priorities

The implementation follows the requested order: security, data integrity, business logic, maintainability, then visual polish. The application is a modular monolith: one deployable Flask service with strict internal boundaries. This is appropriate for an LGU proposal because it is easier to operate and audit than premature microservices while preserving service interfaces that can later be separated.

## Logical components

```mermaid
flowchart TB
    subgraph Channels
      C["Client portal"]
      M["Municipal portal"]
      V["Verifier portal"]
      A["Administrator portal"]
      API["REST-style API"]
    end
    subgraph Application
      AUTH["Authentication and RBAC"]
      WF["Cedula workflow"]
      PAY["Payment processing"]
      DOC["Document and serial-number generation"]
      VER["Verification service"]
      REP["Reporting"]
      AUD["Audit and notification services"]
    end
    DB[("Central database")]
    FILES["Private document storage"]
    C & M & V & A & API --> AUTH
    AUTH --> WF
    WF --> PAY & DOC & AUD
    V --> VER
    M --> REP
    WF & PAY & DOC & VER & REP & AUD --> DB
    DOC --> FILES
```

## Request path

1. A browser submits a CSRF-protected form or calls a versioned endpoint.
2. Flask routes authenticate the session and enforce a server-side role requirement.
3. The route validates input and delegates business decisions to a service.
4. The service enforces state transitions and updates related records in one transaction.
5. SQLAlchemy sends parameterized operations to the central database.
6. The service creates notifications and append-oriented audit events in the same unit of work.
7. The route returns an escaped Jinja view, a constrained JSON response, or a generated document.

## Blueprint boundaries

| Blueprint | Responsibility | Primary roles |
|---|---|---|
| `auth` | Landing page, registration, login, logout | Public/all |
| `client` | Own profile, requests, payments, uploads, downloads | Client |
| `municipal` | Review, decisions, transactions, issuance, reports | Officer/admin |
| `verifier` | Cedula serial-number verification | Public/verifier |
| `admin` | Users, roles, settings, audit logs | Administrator |
| `api` | Health, notifications, status, verification, summary | Mixed; per endpoint |

## Domain services

| Service | Key invariant |
|---|---|
| `CedulaService` | Only defined status transitions are accepted; one issued record per application |
| `PaymentService` | Nonnegative amounts and controlled confirmation by an officer |
| `DocumentService` | Generates the CTC form; the printed serial maps to the centralized record and identifies the issuing office |
| `VerificationService` | Results reveal minimum data and every attempt is logged |
| `TokenService` | Raw token generated with `secrets`, indexed by hash, recoverable only through app-secret encryption |
| `UploadService` | Allowlisted extension plus file-signature validation, randomized private storage key |
| `NotificationService` | User-scoped in-app messages and ownership-checked read state |
| `AuditService` | Material actions produce append-oriented event rows with actor and request context |
| `ReportService` | Read-only aggregates and escaped CSV output |

## State machine

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted
    Submitted --> UnderReview
    UnderReview --> CorrectionRequired
    CorrectionRequired --> Submitted
    UnderReview --> ForPayment
    ForPayment --> PaymentSubmitted
    PaymentSubmitted --> Approved
    UnderReview --> Approved: zero/no-payment policy
    UnderReview --> Rejected
    PaymentSubmitted --> Rejected
    Approved --> Issued
    Issued --> Revoked
    Draft --> Cancelled
```

The current demo assessment is always positive, so its demonstrated happy path requires a confirmed payment. Official policy must replace the illustrative assessment function.

## Scaling path

- Run stateless Gunicorn instances behind an HTTPS load balancer.
- Move rate-limit counters from process memory to Redis.
- Use managed PostgreSQL with connection pooling, point-in-time recovery, and separate migration credentials.
- Move uploaded files to encrypted private object storage; store only object keys and checksums in PostgreSQL.
- Queue slow email/SMS/PDF archival tasks while retaining idempotency keys and audit events.
- Export structured logs, metrics, and traces to an approved monitoring platform.
- Add read replicas or reporting warehouse only when measured load warrants it.

The modular-monolith service boundaries allow these changes without rewriting portal routes or templates.
