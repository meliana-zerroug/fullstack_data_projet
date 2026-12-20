from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository
from app.services.image_storage import ImageStorage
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
    # Le filtre ne lit ni n'écrit d'image : le dossier n'est jamais utilisé.
    images = ImageStorage(Path("/tmp/images-inutilisees"))
    return ItemService(ItemRepository(db), UserRepository(db), images, db)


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


def test_filtre_prix_ac_01_6_borne_negative_ou_trop_precise_refusee(
    client: TestClient,
) -> None:
    response_negative = client.get("/items", params={"tarif_min": "-0.01"})
    response_trop_precise = client.get("/items", params={"tarif_max": "1.001"})

    assert response_negative.status_code == 422
    assert response_negative.json()["detail"][0]["loc"] == ["query", "tarif_min"]
    assert response_trop_precise.status_code == 422
    assert response_trop_precise.json()["detail"][0]["loc"] == ["query", "tarif_max"]


def test_filtre_prix_ac_01_7_borne_non_numerique_refusee(client: TestClient) -> None:
    response = client.get("/items", params={"tarif_min": "cher"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "tarif_min"]


def test_filtre_prix_ac_01_8_minimum_superieur_au_maximum_refuse(
    client: TestClient,
) -> None:
    response = client.get(
        "/items",
        params={"tarif_min": "20.00", "tarif_max": "10.00"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Le tarif minimum ne peut pas dépasser le tarif maximum."
    }


def test_filtre_prix_ac_01_9_api_filtre_public_sans_connexion(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    _creer_items_au_tarif(db, alice, ("5.00", "10.00", "20.00"))

    response = client.get(
        "/items",
        params={
            "q": "Objet",
            "disponible": "true",
            "skip": 1,
            "limit": 1,
            "tarif_min": "10.00",
            "tarif_max": "20.00",
        },
    )

    assert response.status_code == 200
    assert [item["tarif_jour"] for item in response.json()] == ["20.00"]
