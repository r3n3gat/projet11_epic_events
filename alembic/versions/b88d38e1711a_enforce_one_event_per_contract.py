"""enforce one event per contract

Revision ID: b88d38e1711a
Revises: a668a8bc43c5
Create Date: 2025-10-17 12:04:06.747466

"""

from alembic import op
import sqlalchemy as sa  # (optionnel ici mais standard Alembic)

# valeur auto-générée pour `revision` :
revision = "b88d38e1711a"
# head actuel  :
down_revision = "a668a8bc43c5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Unique index sur event.contract_id
    # SQLite ne supporte pas ALTER TABLE ADD CONSTRAINT facilement ;
    # l'index unique est portable et a le même effet sur l'unicité.
    op.create_index(
        "ux_event_contract_id",
        "event",
        ["contract_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_event_contract_id", table_name="event")
