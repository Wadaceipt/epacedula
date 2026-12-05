# Database Design and ERD

The database is the centralized source of truth. Browser code does not receive database credentials. Foreign keys, uniqueness constraints, check constraints, one-to-one relationships, and indexes protect consistency alongside application-layer rules.

```mermaid
erDiagram
    USERS }o--o{ ROLES : assigned_through_user_roles
    USERS ||--o| CLIENT_PROFILES : owns
    CLIENT_PROFILES ||--o{ CEDULA_APPLICATIONS : submits
    MUNICIPAL_OFFICES ||--o{ CEDULA_APPLICATIONS : receives
    CEDULA_APPLICATIONS ||--o{ APPLICATION_STATUS_HISTORY : records
    CEDULA_APPLICATIONS ||--o{ PAYMENTS : has
    CEDULA_APPLICATIONS ||--o{ UPLOADED_DOCUMENTS : supports
    CEDULA_APPLICATIONS ||--o| CEDULA_RECORDS : produces
    CEDULA_RECORDS ||--o{ CEDULA_DOCUMENTS : versions
    CEDULA_RECORDS ||--o| VERIFICATION_TOKENS : legacy_compatibility
    CEDULA_RECORDS ||--o{ VERIFICATION_LOGS : receives
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : causes
```

## Schema catalog

| Table | Purpose | Important integrity controls |
|---|---|---|
| `users` | Authentication identity and lock state | unique indexed email; active flag |
| `roles` | Named RBAC roles | unique indexed code |
| `user_roles` | Many-to-many role assignments | composite primary key; cascading role/user FK |
| `client_profiles` | Client demographic/contact record | one profile per user |
| `municipal_offices` | Issuing-office configuration | unique office code |
| `cedula_applications` | Request and assessment source record | unique reference; nonnegative assessment; indexed status/client/office |
| `application_status_history` | Immutable-intent workflow history | required target status and timestamp; application FK |
| `payments` | Submitted/confirmed demo transactions | unique transaction reference; nonnegative amount |
| `cedula_records` | Authoritative issued/revoked document record | one record per application; unique document reference |
| `cedula_documents` | Generated PDF version metadata | unique `(cedula_record_id, version)`; SHA-256 checksum |
| `verification_tokens` | Legacy token compatibility | retained for safe migration of earlier token-based records; current public verification uses `cedula_records.reference_number` |
| `verification_logs` | Every verification outcome | indexed result/time/fingerprint; nullable record for not-found attempts |
| `uploaded_documents` | Private supporting-file metadata | random unique storage key; content checksum, MIME, and byte count |
| `notifications` | User-scoped in-app updates | indexed user/read/time fields |
| `audit_logs` | Append-oriented accountability events | actor, action, module, target, source context, JSON metadata |
| `system_settings` | Controlled configuration values | unique setting key and explicit value type |

## Key relationships

- A user may hold multiple roles, but the browser never decides which role is active.
- Only a user with a client profile can own applications.
- Every application belongs to one configured municipal office.
- An application may have multiple payment attempts and status-history entries.
- Database uniqueness permits at most one `cedula_record` per application.
- A record may have multiple PDF metadata versions but exactly one verification-token row.
- A verification log may have no record because unsuccessful lookups must still be auditable.
- Audit records may have no user because public verification and system operations are valid actors.

## Cross-database compatibility

Models use SQLAlchemy types and expressions supported by SQLite and PostgreSQL. The project avoids SQLite-only SQL. Alembic migrations use a naming convention so constraints remain manageable in PostgreSQL. `DATABASE_URL` selects the engine; legacy `postgres://` URLs are normalized to `postgresql://`.

The initial executable schema is in `migrations/versions/`. Apply it with `flask db upgrade` rather than manually creating tables in production.

## Concurrency and future hardening

The application derives references after inserting an integer primary key, which avoids count-based numbering races. A formal deployment may replace this with per-office/year database sequences if official numbering requires it. At higher concurrency, add optimistic version checks to application updates and use a transaction isolation policy approved for payment reconciliation.

## Barangay issuance migration (2026-10-07)

Revision `e2a71007` adds user office assignments and staff addresses, office barangay jurisdiction, client purok/street fields, and the sourced `address_locations` table. Run `flask --app run db upgrade` followed by `flask --app run sync-aborlan`. Existing records retain their office IDs. Unassigned legacy issuing officers receive a municipal assignment during sync. New officers require an explicit office assignment.
