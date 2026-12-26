"""accounts, and routes that say how they are doing

Revision ID: 7c1e5a90b2f4
Revises: 392d184bddb5

SQLite cannot add a foreign key in place, so `routes` is rebuilt: copied, dropped and renamed. The rows
of `route_sources` survive that only because migrations run with foreign keys off (SQLite's default;
the app turns them on for itself in db/session.py). A test holds this. The login and route already
there keep an empty owner: they belong to the terminal.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7c1e5a90b2f4"
down_revision: str | Sequence[str] | None = "392d184bddb5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OWNED = ("telegram_logins", "routes")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("first_name", sa.String(60), nullable=False),
        sa.Column("last_name", sa.String(60), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("username", sa.String(30), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("password_changed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_users_email_lower_case")),
        sa.CheckConstraint("username = lower(username)", name=op.f("ck_users_username_lower_case")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
    )
    op.create_table(
        "pending_logins",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("details_encrypted", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_pending_logins_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pending_logins")),
        sa.UniqueConstraint("user_id", name=op.f("uq_pending_logins_user_id")),
    )
    op.create_table(
        "rate_limit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(200), nullable=False),
        sa.Column("at", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rate_limit_events")),
    )
    op.create_index("ix_rate_limit_events_bucket_at", "rate_limit_events", ["bucket", "at"])
    for table in OWNED:
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column("user_id", sa.Integer()))
            batch.create_foreign_key(op.f(f"fk_{table}_user_id_users"), "users", ["user_id"], ["id"], ondelete="CASCADE")
            batch.create_index(op.f(f"ix_{table}_user_id"), ["user_id"], unique=True)
    with op.batch_alter_table("routes") as batch:
        batch.add_column(sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False))
        batch.add_column(sa.Column("state", sa.String(20), server_default="starting", nullable=False))
        batch.add_column(sa.Column("note", sa.Text()))
        batch.add_column(sa.Column("checked_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("last_copied_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    """Accounts go, and what belongs to them. The terminal's own login and route stay."""
    for table in OWNED:
        op.execute(f"DELETE FROM {table} WHERE user_id IS NOT NULL")
    op.execute("DELETE FROM route_sources WHERE route_id NOT IN (SELECT id FROM routes)")
    for table in OWNED:
        op.drop_index(op.f(f"ix_{table}_user_id"), table)
    with op.batch_alter_table("telegram_logins") as batch:
        batch.drop_constraint(op.f("fk_telegram_logins_user_id_users"), type_="foreignkey")
        batch.drop_column("user_id")
    with op.batch_alter_table("routes") as batch:
        batch.drop_constraint(op.f("fk_routes_user_id_users"), type_="foreignkey")
        for column in ("user_id", "enabled", "state", "note", "checked_at", "last_copied_at"):
            batch.drop_column(column)
    op.drop_table("rate_limit_events")
    op.drop_table("pending_logins")
    op.drop_table("users")
