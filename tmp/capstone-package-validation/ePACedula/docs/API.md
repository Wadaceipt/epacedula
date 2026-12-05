# REST-style API

All responses use JSON unless noted. Browser session endpoints rely on the same server-side roles as page routes. State-changing authenticated calls require a CSRF token in `X-CSRFToken`.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Service/database readiness |
| `GET` | `/api/v1/notifications` | Authenticated | Current user's latest notifications |
| `POST` | `/api/v1/notifications/{id}/read` | Owner only | Mark one notification read |
| `POST` | `/api/v1/notifications/read-all` | Authenticated | Mark current user's notifications read |
| `GET` | `/api/v1/applications/{id}` | Owner or officer/admin | Minimal application status |
| `POST` | `/api/v1/verification` | Public, rate limited | Cedula serial-number verification |
| `GET` | `/api/v1/admin/summary` | Officer/admin | Operational summary |

## Verification request

```json
{
  "value": "PAL-2026-000001"
}
```

Possible `result` values are `VALID`, `INVALID`, `REVOKED`, `EXPIRED`, and `NOT_FOUND`. A match returns only serial/reference, issue/validity dates, office, status, and abbreviated holder name.

```json
{
  "result": "VALID",
  "record": {
    "reference_number": "PAL-2026-000001",
    "issue_date": "2026-09-19",
    "valid_until": "2026-12-31",
    "issuing_office": "Sample City Treasurer's Office",
    "status": "VALID",
    "holder": "J. Dela Cruz"
  }
}
```

Every attempt is written to `verification_logs` and the general audit stream. An official integration should add API-client authentication, scoped credentials, contract versioning, idempotency, structured error codes, and an approved data-sharing agreement.

## Address directory

`GET /api/v1/locations` returns Aborlan barangays, PSA PSGC codes/source, and active purok/sitio and street choices. It contains reference names only, with no resident addresses. Municipal application/status/summary endpoints and report exports enforce the issuing officer office assignment.
