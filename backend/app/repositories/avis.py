from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm import aliased

from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_reservation_id(self, reservation_id: int) -> Avis | None:
        stmt = select(Avis).where(Avis.reservation_id == reservation_id)
        return self.db.scalar(stmt)

    def add(self, avis: Avis) -> Avis:
        self.db.add(avis)
        self.db.flush()
        self.db.refresh(avis)
        return avis

    def reputation_pour_item(
        self, item_id: int
    ) -> tuple[float | None, int] | None:
        items_du_proprietaire = aliased(Item)
        stmt = (
            select(func.avg(Avis.note), func.count(Avis.id))
            .select_from(Item)
            .outerjoin(
                items_du_proprietaire,
                items_du_proprietaire.owner_id == Item.owner_id,
            )
            .outerjoin(
                Reservation, Reservation.item_id == items_du_proprietaire.id
            )
            .outerjoin(Avis, Avis.reservation_id == Reservation.id)
            .where(Item.id == item_id)
            .group_by(Item.id)
        )
        result = self.db.execute(stmt).one_or_none()
        if result is None:
            return None

        moyenne, nombre_avis = result
        return (
            float(moyenne) if moyenne is not None else None,
            nombre_avis,
        )
