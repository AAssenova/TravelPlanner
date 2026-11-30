"""add trip plan review status

Revision ID: 20261129_trip_review
Revises: 20261129_initial
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa

revision = "20261129_trip_review"
down_revision = "20261129_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "itineraries",
        sa.Column(
            "review_status",
            sa.String(length=20),
            nullable=False,
            server_default="approved",
        ),
    )


def downgrade():
    op.drop_column("itineraries", "review_status")
