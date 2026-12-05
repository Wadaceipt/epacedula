# Deployment Guide

## Required production configuration

Set these through the hosting platform's secret/environment controls, not source files:

```text
FLASK_ENV=production
SECRET_KEY=<long random secret>
TOKEN_ENCRYPTION_KEY=<different long-lived random secret>
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<database>?sslmode=require
BASE_URL=https://<approved-hostname>
SESSION_COOKIE_SECURE=true
SESSION_TIMEOUT_MINUTES=30
MAX_CONTENT_LENGTH=5242880
UPLOAD_FOLDER=/private/persistent/path
RATELIMIT_STORAGE_URI=redis://<private-redis-host>:6379/0
```

Production startup intentionally fails if either secret is left at its development placeholder, or if both secrets are identical. Keep `TOKEN_ENCRYPTION_KEY` stable across instances and releases; store it in the platform secret manager.

## Release sequence

1. Provision private PostgreSQL, Redis, secrets, object storage, logging, and backups.
2. Build an immutable image from `Dockerfile`.
3. Run tests against the release candidate.
4. Take/verify a database backup.
5. Run `flask db upgrade` as a one-off release task.
6. Deploy `gunicorn --workers 3 --threads 2 --timeout 60 wsgi:app` behind HTTPS.
7. Check `/api/v1/health`, then execute an authorized smoke test.
8. Watch errors, latency, database connections, authentication failures, and verification volume.

Do not run `flask seed` in production.

## Container demonstration

Create an untracked `.env` with distinct `SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` values, `POSTGRES_PASSWORD`, and optional `BASE_URL`, then run:

```bash
docker compose up --build
docker compose exec web flask db upgrade
docker compose exec web flask seed   # demo environment only
```

The compose file demonstrates PostgreSQL compatibility. It is not a complete government production environment.

## Serverless platforms

Flask can run on a Python-capable serverless platform, but the local filesystem may be ephemeral and instances may scale independently. Therefore:

- use managed PostgreSQL and a connection-pool strategy appropriate to serverless concurrency;
- use private object storage rather than `uploads/`;
- use shared rate-limit/session infrastructure where required;
- run Alembic migrations in a controlled release job, never on every request/import;
- set `BASE_URL` to the stable public HTTPS hostname printed with the PDF's serial-verification instructions;
- retain stable encryption keys across instances and deployments.

## PostgreSQL migration

SQLite and PostgreSQL share the same SQLAlchemy models and Alembic migration. Test on a staging clone first:

```bash
export DATABASE_URL='postgresql://...'
flask db upgrade
flask shell
```

Inside the shell, run a read-only sanity query such as `User.query.count()`. If migrating existing data, use an explicit ETL script with validation counts and checksums—do not copy a SQLite file into PostgreSQL.

## Backup and recovery objectives

The adopting authority must define RPO/RTO. At minimum, enable automated snapshots, point-in-time recovery, encrypted off-site backups, documented restore tests, and separate recovery credentials. Audit data and uploaded identity documents may have different retention requirements.

## Recommended health checks

- Liveness: process accepts HTTP.
- Readiness: `GET /api/v1/health` returns HTTP 200 and `database=reachable`.
- Synthetic workflow: authenticated staging-only request through issuance and verification.
- Alerts: elevated HTTP 5xx, DB saturation, migration failure, repeated lockouts, token lookup spikes, storage errors, and backup/restore failures.
