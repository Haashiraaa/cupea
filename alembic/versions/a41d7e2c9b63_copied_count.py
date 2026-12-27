"""how many messages a route has copied

Revision ID: a41d7e2c9b63
Revises: 7c1e5a90b2f4
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a41d7e2c9b63"
down_revision: str | Sequence[str] | None = "7c1e5a90b2f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("routes", sa.Column("copied", sa.BigInteger(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("routes", "copied")
