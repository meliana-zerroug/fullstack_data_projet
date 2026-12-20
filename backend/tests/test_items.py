from io import BytesIO
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models.item import Item
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository
from app.services.image_storage import ImageStorage
from app.services.item import ItemService

NOUVEL_ITEM = {"titre": "Perceuse", "tarif_jour": 15.0}


def image_png() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (4, 4), color="blue").save(buffer, format="PNG")
    return buffer.getvalue()


class _MemoryItemRepository:
    def __init__(self, item: SimpleNamespace) -> None:
        self.item = item

    def get(self, item_id: int) -> SimpleNamespace | None:
        return self.item if self.item.id == item_id else None

    def add(self, item: SimpleNamespace) -> SimpleNamespace:
        return item



def test_anonyme_peut_lister_les_items(client: TestClient, item_velo: Item) -> None:
    response = client.get("/items")
    assert response.status_code == 200
    assert item_velo.id in [item["id"] for item in response.json()]


def test_anonyme_peut_voir_un_item(client: TestClient, item_velo: Item) -> None:
    response = client.get(f"/items/{item_velo.id}")
    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo de ville"


def test_item_inexistant(client: TestClient) -> None:
    assert client.get("/items/999").status_code == 404


def test_id_negatif(client: TestClient) -> None:
    assert client.get("/items/-1").status_code == 422



def test_anonyme_ne_peut_pas_creer_item(client: TestClient) -> None:
    response = client.post("/items", data=NOUVEL_ITEM)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_utilisateur_connecte_cree_un_item(client_alice: TestClient, alice: User) -> None:
    response = client_alice.post("/items", data=NOUVEL_ITEM)
    assert response.status_code == 201
    assert response.json()["owner_id"] == alice.id


def test_titre_trop_court(client_alice: TestClient) -> None:
    response = client_alice.post("/items", data={"titre": "ab", "tarif_jour": 10.0})
    assert response.status_code == 422


def test_owner_id_dans_le_corps_est_refuse(client_alice: TestClient, bob: User) -> None:
    response = client_alice.post("/items", data={**NOUVEL_ITEM, "owner_id": bob.id})
    assert response.status_code == 422



def test_anonyme_ne_peut_pas_modifier(client: TestClient, item_velo: Item) -> None:
    response = client.patch(f"/items/{item_velo.id}", json={"titre": "Vélo rouge"})
    assert response.status_code == 401


def test_proprietaire_peut_modifier(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.patch(f"/items/{item_velo.id}", json={"titre": "Vélo rouge"})
    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo rouge"


def test_autre_utilisateur_ne_peut_pas_modifier(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.patch(f"/items/{item_velo.id}", json={"titre": "Vélo volé"})
    assert response.status_code == 403


def test_anonyme_ne_peut_pas_supprimer(client: TestClient, item_velo: Item) -> None:
    assert client.delete(f"/items/{item_velo.id}").status_code == 401


def test_proprietaire_peut_supprimer(client_alice: TestClient, item_velo: Item) -> None:
    assert client_alice.delete(f"/items/{item_velo.id}").status_code == 204
    assert client_alice.get(f"/items/{item_velo.id}").status_code == 404


def test_autre_utilisateur_ne_peut_pas_supprimer(client_bob: TestClient, item_velo: Item) -> None:
    assert client_bob.delete(f"/items/{item_velo.id}").status_code == 403



@pytest.fixture
def item_service(db: Session, image_storage: ImageStorage) -> ItemService:
    return ItemService(ItemRepository(db), UserRepository(db), image_storage, db)


def test_service_supprimer_l_item_d_un_autre_leve_acces_refuse(
    item_service: ItemService, item_velo: Item, bob: User
) -> None:
    with pytest.raises(AccesRefuse):
        item_service.supprimer(item_velo.id, current_user_id=bob.id)


def test_ac_01_1_cree_item_avec_image_valide(client_alice: TestClient) -> None:
    response = client_alice.post(
        "/items",
        data=NOUVEL_ITEM,
        files={"image": ("original.png", image_png(), "image/png")},
    )

    assert response.status_code == 201
    item = response.json()
    assert "original.png" not in item["image_url"]
    image_path = urlparse(item["image_url"]).path
    image_response = client_alice.get(image_path)
    assert image_response.status_code == 200
    assert image_response.headers["content-type"] == "image/png"


def test_ac_01_2_cree_item_sans_image(client_alice: TestClient) -> None:
    response = client_alice.post("/items", data=NOUVEL_ITEM)

    assert response.status_code == 201
    assert response.json()["image_url"].endswith("/media/placeholder")


def test_ac_01_3_anonyme_ne_peut_pas_creer_item_avec_image(client: TestClient) -> None:
    response = client.post(
        "/items",
        data=NOUVEL_ITEM,
        files={"image": ("image.png", image_png(), "image/png")},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("contenu", "status_code"),
    [(b"fichier corrompu", 422), (b"x" * (5 * 1024 * 1024 + 1), 413)],
    ids=["corrupt", "too-large"],
)
def test_ac_01_4_fichier_rejete_ne_cree_pas_l_item(
    client_alice: TestClient,
    db: Session,
    contenu: bytes,
    status_code: int,
) -> None:
    avant = db.query(Item).count()
    response = client_alice.post(
        "/items",
        data=NOUVEL_ITEM,
        files={"image": ("image.png", contenu, "image/png")},
    )

    assert response.status_code == status_code
    assert db.query(Item).count() == avant


def test_ac_02_1_proprietaire_ajoute_ou_remplace_image(
    client_alice: TestClient, item_velo: Item
) -> None:
    ajout = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("first.png", image_png(), "image/png")},
    )
    assert ajout.status_code == 200
    premiere_cle = urlparse(ajout.json()["image_url"]).path.rsplit("/", 1)[-1]

    remplacement = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("second.png", image_png(), "image/png")},
    )

    assert remplacement.status_code == 200
    seconde_cle = urlparse(remplacement.json()["image_url"]).path.rsplit("/", 1)[-1]
    assert seconde_cle != premiere_cle


@pytest.mark.parametrize("methode", ["put", "delete"])
def test_autre_utilisateur_ne_peut_pas_modifier_image(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: Item,
    methode: str,
) -> None:
    client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("image.png", image_png(), "image/png")},
    )
    if methode == "put":
        response = client_bob.put(
            f"/items/{item_velo.id}/image",
            files={"image": ("autre.png", image_png(), "image/png")},
        )
    else:
        response = client_bob.delete(f"/items/{item_velo.id}/image")

    assert response.status_code == 403


@pytest.mark.parametrize("methode", ["put", "delete"])
def test_anonyme_ne_peut_pas_modifier_image(
    client: TestClient, item_velo: Item, methode: str
) -> None:
    if methode == "put":
        response = client.put(
            f"/items/{item_velo.id}/image",
            files={"image": ("image.png", image_png(), "image/png")},
        )
    else:
        response = client.delete(f"/items/{item_velo.id}/image")

    assert response.status_code == 401


@pytest.mark.parametrize("methode", ["put", "delete"])
def test_item_absent_ne_peut_pas_recevoir_image(
    client_alice: TestClient, methode: str
) -> None:
    if methode == "put":
        response = client_alice.put(
            "/items/999/image",
            files={"image": ("image.png", image_png(), "image/png")},
        )
    else:
        response = client_alice.delete("/items/999/image")

    assert response.status_code == 404


def test_ac_02_5_fichier_invalide_conserve_image_existante(
    client_alice: TestClient, item_velo: Item
) -> None:
    ajout = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("image.png", image_png(), "image/png")},
    )
    image_url = ajout.json()["image_url"]

    response = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("fake.png", b"not an image", "image/png")},
    )

    assert response.status_code == 422
    assert client_alice.get(f"/items/{item_velo.id}").json()["image_url"] == image_url


def test_ac_02_6_proprietaire_retire_image_et_retrait_est_idempotent(
    client_alice: TestClient, item_velo: Item
) -> None:
    client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("image.png", image_png(), "image/png")},
    )

    retrait = client_alice.delete(f"/items/{item_velo.id}/image")
    second_retrait = client_alice.delete(f"/items/{item_velo.id}/image")

    assert retrait.status_code == 204
    assert second_retrait.status_code == 204
    image_url = client_alice.get(f"/items/{item_velo.id}").json()["image_url"]
    assert image_url.endswith("/media/placeholder")


def test_ac_03_1_image_est_publique_dans_liste_et_detail(
    client_alice: TestClient, client: TestClient, item_velo: Item
) -> None:
    ajout = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("image.png", image_png(), "image/png")},
    )
    image_url = ajout.json()["image_url"]

    assert client.get("/items").json()[0]["image_url"] == image_url
    assert client.get(f"/items/{item_velo.id}").json()["image_url"] == image_url
    assert client.get(urlparse(image_url).path).status_code == 200


def test_ac_03_2_image_absente_ou_introuvable_affiche_placeholder(
    client: TestClient, item_velo: Item
) -> None:
    placeholder = client.get("/media/placeholder")
    assert placeholder.status_code == 200

    item_velo.image_key = "a" * 32 + ".png"
    response = client.get(f"/media/{item_velo.image_key}")

    assert response.status_code == 200
    assert response.content == placeholder.content


def test_suppression_item_ne_supprime_pas_l_image_avant_commit(
    client_alice: TestClient, item_velo: Item, image_storage: ImageStorage
) -> None:
    ajout = client_alice.put(
        f"/items/{item_velo.id}/image",
        files={"image": ("image.png", image_png(), "image/png")},
    )
    image_key = urlparse(ajout.json()["image_url"]).path.rsplit("/", 1)[-1]

    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 204
    assert image_storage.lire(image_key) == image_png()


def test_remplacement_supprime_ancienne_image_apres_commit(
    image_storage: ImageStorage,
) -> None:
    ancienne_image = image_png()
    ancienne_cle = image_storage.enregistrer(ancienne_image)
    item = SimpleNamespace(id=1, owner_id=7, image_key=ancienne_cle)
    db = Session()
    db.begin()
    item_service = ItemService(
        _MemoryItemRepository(item), UserRepository(db), image_storage, db
    )

    item_service.ajouter_ou_remplacer_image(
        item.id, image_png(), current_user_id=item.owner_id
    )
    assert image_storage.lire(ancienne_cle) == ancienne_image

    db.commit()
    db.close()

    with pytest.raises(FileNotFoundError):
        image_storage.lire(ancienne_cle)


def test_rollback_nettoie_la_nouvelle_image_et_conserve_l_ancienne(
    image_storage: ImageStorage,
) -> None:
    ancienne_image = image_png()
    ancienne_cle = image_storage.enregistrer(ancienne_image)
    item = SimpleNamespace(id=1, owner_id=7, image_key=ancienne_cle)
    db = Session()
    db.begin()
    item_service = ItemService(
        _MemoryItemRepository(item), UserRepository(db), image_storage, db
    )

    item_service.ajouter_ou_remplacer_image(
        item.id, image_png(), current_user_id=item.owner_id
    )
    nouvelle_cle = item.image_key
    db.rollback()
    db.close()

    assert nouvelle_cle is not None
    with pytest.raises(FileNotFoundError):
        image_storage.lire(nouvelle_cle)
    assert image_storage.lire(ancienne_cle) == ancienne_image