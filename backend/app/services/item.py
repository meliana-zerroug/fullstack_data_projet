import logging
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import (
    AccesRefuse,
    BornesTarifInvalides,
    RessourceIntrouvable,
    StockageImageIndisponible,
)
from app.db.session import apres_commit, apres_rollback
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate
from app.repositories.user import UserRepository
from app.services.image_storage import ImageStorage

logger = logging.getLogger(__name__)

class ItemService:
    def __init__(
        self,
        items: ItemRepository,
        users: UserRepository,
        images: ImageStorage,
        db: Session,
    ) -> None:
        self.items = items
        self.users = users
        self.images = images
        self.db = db

    def _programmer_suppression_image(
        self, image_key: str, *, supprimer_apres_commit: bool
    ) -> None:
        def supprimer() -> None:
            try:
                self.images.supprimer(image_key)
            except StockageImageIndisponible:
                logger.exception("Impossible de supprimer l'image %s", image_key)

        callback = apres_commit if supprimer_apres_commit else apres_rollback
        callback(self.db, supprimer)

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

    def creer(
        self, data: ItemCreate, owner_id: int, contenu_image: bytes | None = None
    ) -> Item:
        image_key = None
        if contenu_image is not None:
            image_key = self.images.enregistrer(contenu_image)
            self._programmer_suppression_image(
                image_key, supprimer_apres_commit=False
            )
        return self.items.add(
            Item(**data.model_dump(), owner_id=owner_id, image_key=image_key)
        )

    def ajouter_ou_remplacer_image(
        self, item_id: int, contenu_image: bytes, current_user_id: int
    ) -> Item:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        nouvelle_cle = self.images.enregistrer(contenu_image)
        self._programmer_suppression_image(
            nouvelle_cle, supprimer_apres_commit=False
        )

        ancienne_cle = item.image_key
        item.image_key = nouvelle_cle
        if ancienne_cle is not None:
            self._programmer_suppression_image(
                ancienne_cle, supprimer_apres_commit=True
            )
        return self.items.add(item)

    def retirer_image(self, item_id: int, current_user_id: int) -> None:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        ancienne_cle = item.image_key
        if ancienne_cle is None:
            return

        item.image_key = None
        self.items.add(item)
        self._programmer_suppression_image(
            ancienne_cle, supprimer_apres_commit=True
        )
    
    def modifier(self, item_id: int, data: ItemUpdate, current_user_id: int) -> Item:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(item, champ, valeur)
        return self.items.add(item)

    def supprimer(self, item_id: int, current_user_id: int) -> None:
        item = self._obtenir_en_tant_que_proprietaire(item_id, current_user_id)
        if item.image_key is not None:
            self._programmer_suppression_image(
                item.image_key, supprimer_apres_commit=True
            )
        self.items.delete(item)