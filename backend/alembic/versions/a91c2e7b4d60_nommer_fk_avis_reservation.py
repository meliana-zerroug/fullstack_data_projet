"""nommer la clé étrangère d'avis vers réservation

Revision ID: a91c2e7b4d60
Revises: 5f745a2e24fc
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "a91c2e7b4d60"
down_revision: Union[str, None] = "5f745a2e24fc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("avis_reservation_id_fkey", "avis", type_="foreignkey")
    op.create_foreign_key(
        "fk_avis_reservation_id_reservations",
        "avis",
        "reservations",
        ["reservation_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_avis_reservation_id_reservations", "avis", type_="foreignkey"
    )
    op.create_foreign_key(
        None,
        "avis",
        "reservations",
        ["reservation_id"],
        ["id"],
        ondelete="CASCADE",
    )
