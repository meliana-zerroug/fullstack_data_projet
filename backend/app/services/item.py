from decimal import Decimal

from app.core.exceptions import AccesRefuse, BornesTarifInvalides, RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate
from app.repositories.user import UserRepository

class ItemService:
    def __init__(self, items: ItemRepository, users: UserRepository) -> None:
        self.items = items
        self.users = users

    def obtenir(self, item_id: int) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def _obtenir_en_tant_que_proprietaire(self, item_id: int, current_user_id: int) -> Item:
        item = self.obtenir(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'êtes pas le propriétaire de cet objet.")
        return item

    def lister(
        self,
        *,
        skip: int,
        limit: int,
        q: str | None,
        disponible: bool | None,
        tarif_min: Decimal | None = None,
        tarif_max: Decimal | None = None,
    ) -> list[Item]:
        if tarif_min is not None and tarif_max is not None and tarif_min > tarif_max:
            raise BornesTarifInvalides("Le tarif minimum ne peut pas dépasser le tarif maximum.")
        return self.items.list_all(
            skip=skip,
            limit=limit,
            q=q,
            disponible=disponible,
            tarif_min=tarif_min,
            tarif_max=tarif_max,
        )

    def creer(self, data: ItemCreate, owner_id: int) -> Item:
        return self.items.add(Item(**data.model_dump(), owner_id=owner_id))
    
    def modifier(self, item_id: int, data: ItemUpdate, current_user_id: int) -> Item:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(item, champ, valeur)
        return self.items.add(item)

    def supprimer(self, item_id: int, current_user_id: int) -> None:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        self.items.delete(item)