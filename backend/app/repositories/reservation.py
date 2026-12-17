from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reservation import Reservation


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def list_all(
        self, *, item_id: int | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        stmt = select(Reservation)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.date_debut, Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def chevauche(self, item_id: int, date_debut: date, date_fin: date) -> bool:
        stmt = (
            select(Reservation.id)
            .where(
                Reservation.item_id == item_id,
                Reservation.statut == "active",
                Reservation.date_debut < date_fin,
                Reservation.date_fin > date_debut,
            )
            .limit(1)
        )
        return self.db.scalar(stmt) is not None

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        self.db.refresh(reservation)
        return reservation