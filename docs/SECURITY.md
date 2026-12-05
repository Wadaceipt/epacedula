# Security Design

## Implemented controls

- Scrypt password hashes through Werkzeug; plaintext passwords are never stored.
- Server-side authorization decorator for every protected portal route.
- Flask-Login session identity, HTTP-only/SameSite cookies, configurable secure cookies, and bounded session lifetime.
- CSRF tokens on state-changing forms and authenticated browser API calls.
- Authentication and verification rate limits, failed-login counters, and 15-minute lock after five failed attempts.
- ORM-based parameter binding and constrained query composition.
- Jinja autoescaping for rendered user data.
- Content Security Policy, frame denial, MIME sniffing prevention, referrer policy, permissions policy, and HSTS on HTTPS.
- Public verification accepts only the normalized, server-issued Cedula serial number.
- The certificate has no QR payload; verification details are resolved server-side from the centralized registry.
- Minimum-data verification response (reference, dates, office, status, abbreviated holder).
- Upload allowlist, secure display filename, randomized storage key, maximum request size, content-signature validation, and protected download routes.
- Append-oriented application/audit history and verification-attempt logs with available IP/user-agent context.
- Consistent certificate and service labeling across the web UI and generated PDF.

## Threat boundary

```mermaid
flowchart LR
    B["Untrusted browser / scanner"] -->|"HTTPS + validated input"| W["Flask application"]
    W -->|"parameterized ORM"| D[("Private database")]
    W -->|"authorized object key"| O["Private document storage"]
    W -->|"structured events"| A["Audit / monitoring"]
```

Role values, prices, statuses, target user IDs, file paths, and verification outcomes from the browser are not trusted. The backend reloads records and applies ownership/role/state rules.

## Production requirements still needed

- Put the service behind managed TLS, WAF/DDoS controls, centralized identity policy, and approved DNS.
- Store `SECRET_KEY`, the separate long-lived `TOKEN_ENCRYPTION_KEY`, database passwords, object-store keys, and integration credentials in a secret manager with rotation procedures.
- Use Redis or another shared limiter backend; process-local memory is suitable only for development.
- Encrypt PostgreSQL, backups, and object storage at rest; enforce TLS in transit.
- Replace local uploads with malware-scanned, encrypted private object storage and short-lived download URLs.
- Add MFA for administrators/officers and a documented account recovery flow.
- Add immutable/WORM audit export or database permissions that deny application-role update/delete on audit tables.
- Centralize security logs and alerts for lockouts, unusual verification volume, privilege changes, revocations, and export activity.
- Perform SAST, dependency scanning, DAST, penetration testing, privacy impact assessment, accessibility review, and incident exercises.
- Define retention and secure deletion for identity documents, logs, sessions, exports, and backups.
- Use a managed KMS-derived encryption key distinct from the session secret in a formal deployment.

## Safe operational rules

- Never run the seeded accounts or sample record in a production database.
- Never place citizen data in a public URL, serial value, or public object-storage path.
- Never expose raw database errors or stack traces to users.
- Never make audit deletion, role change, issuance, or revocation a client-side-only permission.
- Deployment and statutory issuance require the applicable local government approvals and rules.

## Reporting a vulnerability

For a real deployment, replace this section with the LGU-approved private security contact and coordinated-disclosure process. Do not place live citizen data in issue trackers.
