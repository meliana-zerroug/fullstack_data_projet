import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models.item import Item
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository
from app.services.item import ItemService

NOUVEL_ITEM = {"titre": "Perceuse", "tarif_jour": 15.0}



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
    response = client.post("/items", json=NOUVEL_ITEM)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_utilisateur_connecte_cree_un_item(client_alice: TestClient, alice: User) -> None:
    response = client_alice.post("/items", json=NOUVEL_ITEM)
    assert response.status_code == 201
    assert response.json()["owner_id"] == alice.id


def test_titre_trop_court(client_alice: TestClient) -> None:
    response = client_alice.post("/items", json={"titre": "ab", "tarif_jour": 10.0})
    assert response.status_code == 422


def test_owner_id_dans_le_corps_est_refuse(client_alice: TestClient, bob: User) -> None:
    response = client_alice.post("/items", json={**NOUVEL_ITEM, "owner_id": bob.id})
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
def item_service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db), UserRepository(db))


def test_service_supprimer_l_item_d_un_autre_leve_acces_refuse(
    item_service: ItemService, item_velo: Item, bob: User
) -> None:
    with pytest.raises(AccesRefuse):
        item_service.supprimer(item_velo.id, current_user_id=bob.id)