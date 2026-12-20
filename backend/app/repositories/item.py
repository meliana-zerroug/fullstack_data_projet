from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def get_by_image_key(self, image_key: str) -> Item | None:
        stmt = select(Item).where(Item.image_key == image_key)
        return self.db.scalar(stmt)

    def list_all(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
        tarif_min: Decimal | None = None,
        tarif_max: Decimal | None = None,
    ) -> list[Item]:
        stmt = select(Item).options(selectinload(Item.owner))
        if q is not None:
            q = q.strip()
        if q:
            stmt = stmt.where(Item.titre.ilike(f"%{q}%"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        if tarif_min is not None:
            stmt = stmt.where(Item.tarif_jour >= tarif_min)
        if tarif_max is not None:
            stmt = stmt.where(Item.tarif_jour <= tarif_max)
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()