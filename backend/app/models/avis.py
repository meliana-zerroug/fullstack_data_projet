from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Avis(Base):
    __tablename__ = "avis"
    __table_args__ = (
        UniqueConstraint("reservation_id", name="uq_avis_reservation_id"),
        CheckConstraint("note BETWEEN 1 AND 5", name="chk_avis_note"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reservation_id: Mapped[int] = mapped_column(
        ForeignKey(
            "reservations.id",
            ondelete="CASCADE",
            name="fk_avis_reservation_id_reservations",
        ),
        nullable=False,
    )
    note: Mapped[int] = mapped_column(nullable=False)
    commentaire: Mapped[str | None] = mapped_column(String(1000))

    reservation: Mapped["Reservation"] = relationship()
