import json
import csv
from pathlib import Path

import click
from flask.cli import with_appcontext

from app.extensions import db
from app.models import VerificationToken
from app.services.token_service import TokenService
from seed import seed_database, seed_barangay_demo_users
from app.locations import initialize_aborlan


def register_commands(app):
    @app.cli.command("seed-barangay-demo-users")
    @click.option("--output", type=click.Path(path_type=Path), help="Create a new credential CSV; existing files are never overwritten.")
    @with_appcontext
    def seed_barangay_users(output):
        """Create 19 office-scoped demo logins without changing existing accounts."""
        created_output = False
        try:
            if output and output.exists():
                raise ValueError("Output already exists. Choose a new filename to preserve existing credentials.")
            rows = seed_barangay_demo_users()
            if output:
                with output.open("x", encoding="utf-8-sig", newline="") as handle:
                    created_output = True
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            if created_output:
                output.unlink()
            raise click.ClickException(str(exc)) from exc
        if output:
            click.echo(f"{len(rows)} barangay demo accounts ready ({sum(row['status'] == 'CREATED' for row in rows)} created). Credentials: {output}")
        else:
            click.echo(json.dumps(rows, indent=2))

    @app.cli.command("sync-aborlan")
    @with_appcontext
    def sync_aborlan():
        """Initialize Aborlan offices and sourced locations, retaining existing records."""
        initialize_aborlan()
        db.session.commit()
        click.echo("Aborlan: 19 barangay offices and address directory synchronized.")

    @app.cli.command("init-db")
    @with_appcontext
    def init_db():
        """Create local development tables (migrations are preferred in production)."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("seed")
    @with_appcontext
    def seed():
        """Load idempotent, clearly fictional demonstration data."""
        result = seed_database()
        click.echo(json.dumps(result, indent=2))

    @app.cli.command("repair-verification-tokens")
    @with_appcontext
    def repair_verification_tokens():
        """Migrate legacy tokens and replace ciphertext whose key was lost."""
        repaired = 0
        for token_record in VerificationToken.query.all():
            _, rotated = TokenService.recover_or_rotate(token_record)
            repaired += int(rotated)
        db.session.commit()
        click.echo(f"Verification token repair complete: {repaired} rotated or migrated.")
