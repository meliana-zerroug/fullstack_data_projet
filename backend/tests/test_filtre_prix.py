from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository
from app.services.item import ItemService


def _creer_items_au_tarif(db: Session, owner: User, tarifs: tuple[str, ...]) -> None:
    for index, tarif in enumerate(tarifs):
        db.add(
            Item(
                owner_id=owner.id,
                titre=f"Objet {index}",
                tarif_jour=Decimal(tarif),
            )
        )
    db.flush()


def _service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db), UserRepository(db))


def test_filtre_prix_ac_01_1_bornes_inclusives(db: Session, alice: User) -> None:
    _creer_items_au_tarif(db, alice, ("10.00", "15.00", "20.00"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q=None,
        disponible=None,
        tarif_min=Decimal("10.00"),
        tarif_max=Decimal("20.00"),
    )

    assert [item.tarif_jour for item in items] == [
        Decimal("10.00"),
        Decimal("15.00"),
        Decimal("20.00"),
    ]


def test_filtre_prix_ac_01_1_filtre_avant_pagination(db: Session, alice: User) -> None:
    _creer_items_au_tarif(db, alice, ("5.00", "10.00", "20.00"))

    items = _service(db).lister(
        skip=1,
        limit=1,
        q=None,
        disponible=None,
        tarif_min=Decimal("10.00"),
        tarif_max=Decimal("20.00"),
    )

    assert [item.tarif_jour for item in items] == [Decimal("20.00")]


def test_filtre_prix_ac_01_2_minimum_seul(db: Session, alice: User) -> None:
    _creer_items_au_tarif(db, alice, ("5.00", "10.00", "20.00"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q=None,
        disponible=None,
        tarif_min=Decimal("10.00"),
    )

    assert [item.tarif_jour for item in items] == [Decimal("10.00"), Decimal("20.00")]


def test_filtre_prix_ac_01_3_maximum_seul(db: Session, alice: User) -> None:
    _creer_items_au_tarif(db, alice, ("5.00", "10.00", "20.00"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q=None,
        disponible=None,
        tarif_max=Decimal("10.00"),
    )

    assert [item.tarif_jour for item in items] == [Decimal("5.00"), Decimal("10.00")]


def test_filtre_prix_ac_01_4_sans_borne(db: Session, alice: User) -> None:
    _creer_items_au_tarif(db, alice, ("5.00", "10.00", "20.00"))

    items = _service(db).lister(skip=0, limit=20, q=None, disponible=None)

    assert [item.tarif_jour for item in items] == [
        Decimal("5.00"),
        Decimal("10.00"),
        Decimal("20.00"),
    ]
