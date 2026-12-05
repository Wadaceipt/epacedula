# ePACedula

**Electronic Aborlan Community Tax Certificate Management and Verification System**

> An Aborlan Community Tax Certificate service with barangay issuance and centralized municipal oversight. Development seed accounts and transactions are fictional; using this application does not establish LGU authorization.

ePACedula is a Flask application for a centralized Cedula request, processing, issuance, and verification workflow. It deliberately separates the client, municipal, verifier, and system-administration experiences while keeping business rules and all persistent data behind the backend.

## What is implemented

- Application factory, Flask Blueprints, services, repositories, SQLAlchemy models, and migrations
- Client registration, secure login/logout, account lock protection, and role-based access control
- Client draft → review → submit → payment → issue workflow, including correction/resubmission
- Protected PDF/PNG/JPEG supporting-document uploads with content-signature validation
- Municipal review queue, internal notes, approval/rejection, payment confirmation, issuance, reissuance, and revocation
- Community Tax Certificate PDF with the issuing office, address, serial number, and registry status
- Unique printed Cedula serial number registered against the centralized record
- Public/mobile serial-number verifier with rate limiting, audit logging, and minimum-data results
- System administration for account status, role assignments, settings, and audit visibility
- In-app notifications with read/read-all actions and extension points for future email/SMS adapters
- Persistent user-to-administrator support chat, unread/seen indicators, and session-based online/offline presence
- Treasury allocation and acknowledgment records, client payment-distribution visibility, and collection/balance totals
- Monthly barangay request leaders, including ties and Manila-time reporting boundaries
- CSV application export, PDF management summary, payment records, and verification activity
- Append-oriented audit events for authentication, workflows, payments, documents, roles, settings, and verification
- SQLite development mode and PostgreSQL production configuration through `DATABASE_URL`
- Responsive municipal, client, verifier, and administrator interfaces
- Automated end-to-end, authorization, verification/privacy, and document-generation tests

## Shared interface system

Support messages are available through **Messages & support** or the floating
**Messages** button. Administrators can also select **Chat** beside a user.
Treasury records are under **Treasury & remittances**; residents can select
**View shares & receipts** in **Payments**. See
[support and treasury workflow](docs/SUPPORT_TREASURY.md) for the allocation
basis, operating steps, reporting definitions, and validation evidence.

Existing installations must run `flask --app run.py db upgrade` to create the
additional tables before using this release. The local workspace database has
already been upgraded with a backup and preserved-record checks.

All roles share a navy, teal, and white interface based on the Aborlan screen references, with consistent forms,
record tables, navigation, notification controls, dialogs, and locally bundled
SVG icons. The public landing page, sign-in, registration, and verifier use the
same typography and color system. The active stylesheet is
`app/static/css/ui.css` with `app/static/css/capstone.css` providing the shared
capstone layout. Pages use the available width, with responsive navigation,
cards and tables across the resident, barangay staff, municipal treasury,
administrator and verifier accounts.

Search inputs update after a short typing delay; status, sorting, date and chart
selectors update immediately without an Apply or Filter button. Lists use
server-side pagination and preserve the current search and sort. Dashboards and
record lists check the database every 12 seconds while the tab is visible, so
other accounts' changes appear automatically. Updates pause while a dialog is
open and preserve search focus. This is polling, not a WebSocket connection.

Admin account, office and setting forms open in dialogs. Address additions and
imports also use dialogs. Barangay and treasury staff can record an office
receipt, confirm or request correction, approve and issue a certificate within
their authorized office scope. Receipt validation blocks underpayments and
duplicate references. Internal notes are separate from resident-facing
correction instructions. Public serial verification automatically checks a
complete serial and displays only the permitted registry fields.

## Aborlan barangay issuance

- Registration uses the 19 barangays and geographic codes from PSA/PSGC.
- Purok, sitio, and street choices depend on the selected barangay.
- Sourced sublocations are available immediately; the full sublocation list is
  incomplete because public PSGC data stops at barangay level.
- Administrators can maintain names or import certified CSV lists through
  **Address directory**. Unlisted resident entries remain private profile data.
- **Users & roles** shows residents' home locations and staff office assignments.
- A barangay officer can process, issue, download, revoke, reissue, and export
  only their assigned office records. Municipal treasury officers and admins
  oversee all offices in the shared database.
- Every barangay has an issuing office; add a staff account and assign that
  office to enable its officers' access.
- The admin overview includes submitted-request/issuance bar charts for each
  barangay, a status donut, and a monthly issuance trend. Select year, month,
  barangay or chart order for automatic updates. Click a chart row to inspect
  its activity. The monthly trend covers the selected year. Municipal treasury is separate;
  counts follow the issuing office's jurisdiction. Applicant totals are distinct
  people, while request totals count submitted applications.

For an existing database, back it up and run from this project folder:

```powershell
.venv\Scripts\python.exe -m flask --app run db upgrade
.venv\Scripts\python.exe -m flask --app run sync-aborlan
```

`sync-aborlan` adds reference data and retains existing accounts and transaction
history. It assigns previously unassigned legacy officers to municipal oversight.
Use `seed` only for development data. See [Directory sources](docs/ABORLAN_DIRECTORY.md).

## Architecture

```mermaid
flowchart TB
    U["Clients, officers, admins, verifiers"] --> P["Jinja web portals / REST endpoints"]
    P --> A["Flask application layer"]
    A --> S["Domain services"]
    S --> R["SQLAlchemy repositories and models"]
    R --> D[("Central SQLite / PostgreSQL database")]
    S --> X["PDF, serial registry, protected file storage"]
    S --> N["In-app notifications"]
    S --> L["Audit and verification logs"]
```

The browser never receives database credentials and never connects directly to the database. All permission decisions are repeated on the server. See [Architecture](docs/ARCHITECTURE.md), [Database](docs/DATABASE.md), and [Security](docs/SECURITY.md).

## Project structure

```text
ePACedula/
├── app/
│   ├── admin/              # User, role, setting, and audit UI
│   ├── api/                # Versioned JSON endpoints
│   ├── auth/               # Registration, login, logout
│   ├── client/             # Citizen workflows
│   ├── municipal/          # Officer workflows and reports
│   ├── verifier/           # Public/authenticated verification
│   ├── models/             # Normalized SQLAlchemy schema
│   ├── repositories/       # Query composition
│   ├── services/           # Workflow, payment, PDF, token, audit, upload logic
│   ├── security/           # RBAC decorator and response headers
│   ├── static/             # Responsive CSS and vanilla JavaScript
│   ├── templates/          # Jinja portal views
│   ├── __init__.py         # Application factory
│   ├── cli.py              # init-db and seed CLI commands
│   └── extensions.py       # SQLAlchemy, login, CSRF, limiter, migrations
├── docs/                   # Architecture, schema, API, security, deployment
├── migrations/             # Alembic migration environment and initial schema
├── tests/                  # Automated security and workflow tests
├── uploads/                # Local-only protected uploads (external storage in production)
├── config.py               # Environment-based configuration
├── seed.py                 # Idempotent fictional demo data
├── run.py                  # Development entry point
├── wsgi.py                 # Production WSGI entry point
├── Dockerfile
├── docker-compose.yml
├── Procfile
├── requirements.txt
└── .env.example
```

## Quick start: SQLite

Python 3.11+ is recommended.

### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
export FLASK_APP=run.py
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export TOKEN_ENCRYPTION_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
flask db upgrade
flask seed
flask run
```

### Windows CMD

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
set FLASK_APP=run.py
python -c "import secrets; print(secrets.token_urlsafe(48))"
set SECRET_KEY=PASTE_THE_GENERATED_VALUE_HERE
python -c "import secrets; print(secrets.token_urlsafe(48))"
set TOKEN_ENCRYPTION_KEY=PASTE_A_DIFFERENT_GENERATED_VALUE_HERE
flask db upgrade
flask seed
flask run
```

### Windows PowerShell

PowerShell uses `$env:NAME`, not the CMD-only `set NAME=value` syntax. Run the
commands from the folder that contains `run.py`:

```powershell
cd "C:\path\to\ePACedula"
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$env:FLASK_APP = "run.py"
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
$env:TOKEN_ENCRYPTION_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
python -m flask db upgrade
python -m flask seed
python -m flask run
```

If the `python` command points to another application's bundled interpreter,
activate `.venv` first as shown above or use the full path to the intended
Python installation when creating the virtual environment.

Open `http://127.0.0.1:5000`. The seed command prints the sample Cedula serial number and these fictional accounts:

| Role | Email | Password |
|---|---|---|
| System administrator | `admin@demo.epacedula.ph` | `AdminDemo2026!` |
| Municipal officer | `officer@demo.epacedula.ph` | `OfficerDemo2026!` |
| Client | `client@demo.epacedula.ph` | `ClientDemo2026!` |
| Verifier | `verifier@demo.epacedula.ph` | `VerifyDemo2026!` |

Change or remove demo credentials before any shared deployment. `flask seed` is idempotent and intended only for development/demonstration.

## Demonstration workflow

1. Sign in as the client and create a request. Save, review, and submit it.
2. Sign in as the officer. Open the request, start review, and send it for payment.
3. Return as the client and submit demo payment details.
4. Return as the officer. Confirm payment, approve, then issue the eCedula.
5. Return as the client and download the generated PDF.
6. Open `/verifier` and enter the serial number printed on the PDF.
7. Open verification activity or the admin audit log to confirm the event was recorded.

The seed command also creates one fully issued record so every portal has immediate sample content.

## PostgreSQL production setup

1. Create a PostgreSQL database and a least-privilege application user.
2. Set `DATABASE_URL` with the platform's secret manager, for example:

   ```text
   postgresql://USER:PASSWORD@HOST:5432/epacedula?sslmode=require
   ```

3. Set distinct, long-lived `SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` values, public HTTPS `BASE_URL`, `SESSION_COOKIE_SECURE=true`, and a shared Redis-backed `RATELIMIT_STORAGE_URI` for multiple workers. Store both keys in the platform secret manager and do not rotate `TOKEN_ENCRYPTION_KEY` without a planned document-token migration.
4. Run `flask db upgrade` as a release/migration step.
5. Start `gunicorn --workers 3 --threads 2 wsgi:app`.
6. Use private object storage with short-lived authorized downloads instead of local `uploads/` on ephemeral/serverless hosts.

Detailed cloud and container instructions are in [Deployment](docs/DEPLOYMENT.md).

## Environment variables

| Variable | Purpose | Development default |
|---|---|---|
| `FLASK_ENV` | `development`, `testing`, or `production` | `development` |
| `SECRET_KEY` | Flask sessions and CSRF signing | unsafe development placeholder |
| `TOKEN_ENCRYPTION_KEY` | Migration support for encrypted tokens from earlier application versions | separate unsafe development placeholder |
| `DATABASE_URL` | SQLAlchemy SQLite or PostgreSQL URL | local SQLite file |
| `BASE_URL` | Canonical portal URL printed with serial-verification instructions | `http://127.0.0.1:5000` |
| `SESSION_COOKIE_SECURE` | Restrict session cookies to HTTPS | `false` |
| `SESSION_TIMEOUT_MINUTES` | Authenticated session lifetime | `30` |
| `MAX_CONTENT_LENGTH` | Request/upload ceiling in bytes | `5242880` |
| `UPLOAD_FOLDER` | Protected local upload directory | project `uploads/` |
| `RATELIMIT_STORAGE_URI` | Limiter state backend | process-local memory |

Never commit `.env`, live credentials, database dumps, or production secret keys.

Interface icons are bundled from [Lucide](https://lucide.dev) under the ISC
license (`app/static/vendor/lucide/LICENSE`) so the portals remain usable
without loading a third-party icon CDN.

Earlier prototype databases may still contain encrypted verification-token records.
Configure a stable `TOKEN_ENCRYPTION_KEY` and run `flask repair-verification-tokens`
when migrating that legacy data. Current PDFs and public verification no longer depend
on those tokens; they use the unique printed Cedula serial number.

## Database and migrations

For a fresh database:

```bash
flask db upgrade
flask seed          # development/demo only
```

After intentional model changes:

```bash
flask db migrate -m "describe the change"
flask db upgrade
```

Review generated migration code before applying it. Back up production data and test both upgrade and rollback in staging. `flask init-db` exists only as a beginner-friendly local shortcut; deployment should use migrations.

## Tests

```bash
pytest
pytest --cov=app --cov-report=term-missing
```

The included suite verifies the complete client-to-verifier workflow, generated PDF, verification privacy, RBAC boundaries, security headers, login audit events, and invalid transition protection.

The release checks performed for this package are recorded in [Validation](docs/VALIDATION.md).

## Production adoption gates

The code is a proposal-quality technical foundation, not a declaration of government readiness. Before official use, the relevant LGU and its legal, treasury, records, privacy, cybersecurity, accessibility, and procurement authorities must define and approve:

- lawful basis, privacy notice, data-sharing rules, retention, deletion, and breach response;
- official Community Tax Certificate computation, validity, numbering, signatory, and revocation rules;
- document signing/sealing and evidentiary/legal requirements;
- identity proofing and authoritative registry integrations;
- accredited payment gateway, reconciliation, official receipt, refund, and accounting controls;
- production object storage, encryption/key management, backups, disaster recovery, observability, WAF, and incident response;
- penetration testing, vulnerability management, dependency patching, accessibility testing, and operational support;
- formal authorization to remove or change prototype labeling.

Until those gates are satisfied, keep all **Prototype**, **Proposed System**, and **Sample Data** labels intact.
