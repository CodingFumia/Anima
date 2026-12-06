"""Add the single local user profile."""

import sqlalchemy as sa
from alembic import op


revision = "3d64aab51f28"
down_revision = "da582606c773"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_profile",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("display_name", sa.String(80), nullable=True),
        sa.Column("preferred_nickname", sa.String(80), nullable=True),
        sa.Column("pronouns", sa.String(40), nullable=True),
        sa.Column("preferred_language", sa.String(60), nullable=True),
        sa.Column("interests", sa.String(300), nullable=True),
        sa.Column("personal_description", sa.String(500), nullable=True),
        sa.Column("communication_preferences", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_user_profile_singleton"),
    )


def downgrade() -> None:
    op.drop_table("user_profile")
