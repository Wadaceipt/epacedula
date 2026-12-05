# Validation Record

Earlier validation was recorded on 2026-09-24. See the 2026-10-07 update below.

| Check | Result |
|---|---|
| Python bytecode compilation | Passed |
| Automated tests | 14 passed |
| End-to-end client → officer → payment → issuance → PDF → verifier flow | Passed |
| RBAC negative-access tests | Passed |
| Verification minimum-data/privacy test | Passed |
| Upload extension and content-signature test | Passed |
| Fresh Alembic migration on SQLite | Passed; 17 application tables created |
| Installed dependency consistency (`pip check`) | No broken requirements |
| Requirement vulnerability audit (`pip-audit`) | No known vulnerabilities at validation time |
| Seed idempotency and PDF generation | Passed |
| Client, officer, admin, verifier, report, and CSV route smoke checks | Passed; 32 rendered pages checked |
| Shared light interface asset and Jinja template loading | Passed across public and authenticated role routes |
| Shared stylesheet structural syntax | Passed; balanced rule blocks |

Re-run all checks after changing dependencies, models, security configuration, or deployment infrastructure. A clean automated scan does not replace an LGU-approved privacy assessment, penetration test, accessibility review, or production authorization.

## 2026-10-07 Aborlan UI and barangay workflow update

- Full pytest suite: 26 passed, including complete client-to-officer-to-verifier and barangay issuance workflows.
- Directory and registration tests cover PSA's 19 barangays, office initialization, dependent selections, manual address fallback, invalid selections, CSV import rollback, and duplicate imports.
- Office authorization tests cover cross-office record access, issuance actions, downloads, revocation/reissue, report CSV exports, payment/record listings, and summary statistics.
- All public and role panels render successfully without the removed labels.
- Browser review covered landing, login, registration dropdown behavior, administrative overview, municipal dashboard, citizen dashboard, verifier, and mobile navigation. Layout checks at 1440px and 390px showed no page overflow.
- Certificate PDF was generated, rendered with Poppler, and visually reviewed.
- Python compilation and JavaScript syntax checks passed.
- SQLite migration e2a71007 applied after an SQLite backup; Flask-Migrate reported no outstanding schema operations. Original accounts and transaction records were retained.
- Complete purok/street coverage remains unavailable from the public PSA PSGC dataset; 18 source-backed sublocations are preloaded, with admin maintenance/import available.

## 2026-10-07 admin barangay analytics

- 30 tests passed after adding barangay analytics and authenticated error-page regression coverage.
- Comparative horizontal bars show submitted applications and issuance events for every Aborlan barangay, with municipal treasury listed separately. Drafts are excluded from request counts.
- The year filter uses Manila-local boundaries for submission timestamps and the recorded issue date for certificates. Multiple issuing offices in one barangay are aggregated.
- Barangay inspection filters the status donut and monthly issuance trend. Unique applicants are counted separately from applications. The comparison chart retains every barangay for context.
- Filters, click-through selection, zero-data states, admin-only access, different submission/issuance years, and multiple requests from the same applicant were verified.
- Browser QA used a read-only in-memory snapshot of local records; chart panels showed no horizontal overflow at desktop and mobile widths. No sample users or transactions were added to the live database.

The existing localhost server returned HTTP 200 for the filtered admin dashboard with all three chart sections present. Authenticated missing-path pages also return 404 with the shared navigation instead of an error.
