"""Aborlan directory and barangay office assignments.

Revision ID: e2a71007
Revises: d1ef66cb3145
"""
from alembic import op
import sqlalchemy as sa

revision = "e2a71007"
down_revision = "d1ef66cb3145"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("municipal_offices") as batch:
        batch.add_column(sa.Column("barangay", sa.String(120)))
        batch.create_index("ix_municipal_offices_barangay", ["barangay"])
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("office_id", sa.Integer()))
        for name, size in (("barangay", 120), ("purok", 120), ("street", 120), ("address_line", 255)):
            batch.add_column(sa.Column(name, sa.String(size)))
        batch.create_foreign_key("fk_users_office_id", "municipal_offices", ["office_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_users_office_id", ["office_id"])
    with op.batch_alter_table("client_profiles") as batch:
        batch.add_column(sa.Column("purok", sa.String(120)))
        batch.add_column(sa.Column("street", sa.String(120)))
    op.create_table("address_locations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("barangay", sa.String(120), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("source", sa.String(500), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("barangay", "kind", "name", name="uq_address_location"),
        sa.CheckConstraint("kind IN ('PUROK', 'SITIO', 'STREET')", name="address_location_kind"))
    op.create_index("ix_address_locations_barangay", "address_locations", ["barangay"])


def downgrade():
    op.drop_table("address_locations")
    with op.batch_alter_table("client_profiles") as batch:
        batch.drop_column("street")
        batch.drop_column("purok")
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("fk_users_office_id", type_="foreignkey")
        batch.drop_index("ix_users_office_id")
        for name in ("office_id", "barangay", "purok", "street", "address_line"):
            batch.drop_column(name)
    with op.batch_alter_table("municipal_offices") as batch:
        batch.drop_index("ix_municipal_offices_barangay")
        batch.drop_column("barangay")
