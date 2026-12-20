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


def _creer_items(db: Session, owner: User, titres: tuple[str, ...]) -> None:
    for titre in titres:
        db.add(
            Item(
                owner_id=owner.id,
                titre=titre,
                tarif_jour=Decimal("10.00"),
            )
        )
    db.flush()


def _service(db: Session) -> ItemService:
    # Le filtre ne lit ni n'écrit d'image : le dossier n'est jamais utilisé.
    images = ImageStorage(Path("/tmp/images-inutilisees"))
    return ItemService(ItemRepository(db), UserRepository(db), images, db)


def test_filtre_nom_ac_01_1_sous_chaine_insensible_a_la_casse(
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q="VÉLO",
        disponible=None,
    )

    assert [item.titre for item in items] == ["Vélo de ville"]


def test_filtre_nom_ac_01_2_sans_critere(db: Session, alice: User) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q=None,
        disponible=None,
    )

    assert [item.titre for item in items] == ["Vélo de ville", "Perceuse"]


def test_filtre_nom_ac_01_3_espaces_en_debut_fin_ignores(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    response = client.get("/items", params={"q": "  vélo  "})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]


def test_filtre_nom_ac_01_5_api_recherche_publique_sans_connexion(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    response = client.get("/items", params={"q": "perceuse"})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Perceuse"]


def test_filtre_nom_ac_01_7_filtre_avant_pagination(
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo route", "Perceuse", "Vélo ville"))

    items = _service(db).lister(
        skip=1,
        limit=1,
        q="vélo",
        disponible=None,
    )

    assert [item.titre for item in items] == ["Vélo ville"]


def test_filtre_nom_ac_01_2_chaine_vide_ne_filtre_pas(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    response = client.get("/items", params={"q": "   "})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == [
        "Vélo de ville",
        "Perceuse",
    ]


def test_filtre_nom_ac_01_4_aucun_resultat_retourne_liste_vide(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    response = client.get("/items", params={"q": "tondeuse"})

    assert response.status_code == 200
    assert response.json() == []


def test_filtre_nom_ac_01_5_recherche_combinee_avec_disponibilite(
    client: TestClient,
    db: Session,
    alice: User,
) -> None:
    velo = Item(
        owner_id=alice.id,
        titre="Vélo disponible",
        tarif_jour=Decimal("10.00"),
        disponible=True,
    )
    velo_indisponible = Item(
        owner_id=alice.id,
        titre="Vélo indisponible",
        tarif_jour=Decimal("10.00"),
        disponible=False,
    )
    db.add_all([velo, velo_indisponible])
    db.flush()

    response = client.get(
        "/items",
        params={"q": "vélo", "disponible": "true"},
    )

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Vélo disponible"]


def test_filtre_nom_ac_01_7_premiere_page_appliquee_apres_filtre(
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Perceuse", "Vélo route", "Vélo ville"))

    items = _service(db).lister(
        skip=0,
        limit=1,
        q="vélo",
        disponible=None,
    )

    assert [item.titre for item in items] == ["Vélo route"]


def test_filtre_nom_ac_01_4_aucune_correspondance_service(
    db: Session,
    alice: User,
) -> None:
    _creer_items(db, alice, ("Vélo de ville", "Perceuse"))

    items = _service(db).lister(
        skip=0,
        limit=20,
        q="tondeuse",
        disponible=None,
    )

    assert items == []
