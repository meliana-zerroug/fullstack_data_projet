from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User


def corps(item: Item) -> dict:
    return {"item_id": item.id, "date_debut": "2027-04-10", "date_fin": "2027-04-12"}


ANNULER = {"statut": "annulee"}



def test_anonyme_ne_peut_pas_reserver(client: TestClient, item_velo: Item) -> None:
    assert client.post("/reservations", json=corps(item_velo)).status_code == 401


def test_utilisateur_connecte_reserve(client_bob: TestClient, item_velo: Item, bob: User) -> None:
    response = client_bob.post("/reservations", json=corps(item_velo))
    assert response.status_code == 201
    assert response.json()["borrower_id"] == bob.id
    assert response.json()["statut"] == "active"


def test_dates_a_l_envers(client_bob: TestClient, item_velo: Item) -> None:
    mauvaises_dates = {"item_id": item_velo.id, "date_debut": "2027-04-12", "date_fin": "2027-04-10"}
    assert client_bob.post("/reservations", json=mauvaises_dates).status_code == 422



def test_anonyme_ne_peut_pas_lister(client: TestClient) -> None:
    assert client.get("/reservations").status_code == 401


def test_utilisateur_connecte_peut_lister(client_bob: TestClient) -> None:
    assert client_bob.get("/reservations").status_code == 200



def test_anonyme_ne_peut_pas_annuler(client: TestClient, reservation_de_bob: Reservation) -> None:
    response = client.patch(f"/reservations/{reservation_de_bob.id}", json=ANNULER)
    assert response.status_code == 401


def test_emprunteur_peut_annuler(client_bob: TestClient, reservation_de_bob: Reservation) -> None:
    response = client_bob.patch(f"/reservations/{reservation_de_bob.id}", json=ANNULER)
    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_proprietaire_de_l_objet_peut_annuler(
    client_alice: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client_alice.patch(f"/reservations/{reservation_de_bob.id}", json=ANNULER)
    assert response.status_code == 200


def test_autre_utilisateur_ne_peut_pas_annuler(
    client_carol: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client_carol.patch(f"/reservations/{reservation_de_bob.id}", json=ANNULER)
    assert response.status_code == 403


def test_annuler_deux_fois(client_bob: TestClient, reservation_de_bob: Reservation) -> None:
    url = f"/reservations/{reservation_de_bob.id}"
    assert client_bob.patch(url, json=ANNULER).status_code == 200
    assert client_bob.patch(url, json=ANNULER).status_code == 409


def test_ac_01_1_proprietaire_termine_reservation_active(
    client_alice: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client_alice.post(f"/reservations/{reservation_de_bob.id}/terminer")

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_2_anonyme_ne_peut_pas_terminer(
    client: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client.post(f"/reservations/{reservation_de_bob.id}/terminer")

    assert response.status_code == 401
    assert reservation_de_bob.statut == "active"


def test_ac_01_3_emprunteur_et_autre_utilisateur_ne_peuvent_pas_terminer(
    client_bob: TestClient,
    client_carol: TestClient,
    reservation_de_bob: Reservation,
) -> None:
    url = f"/reservations/{reservation_de_bob.id}/terminer"

    assert client_bob.post(url).status_code == 403
    assert client_carol.post(url).status_code == 403
    assert reservation_de_bob.statut == "active"


@pytest.mark.parametrize("statut", ["annulee", "terminee"])
def test_ac_01_4_reservation_annulee_ou_terminee_reste_inchangee(
    client_alice: TestClient, reservation_de_bob: Reservation, statut: str
) -> None:
    reservation_de_bob.statut = statut

    response = client_alice.post(f"/reservations/{reservation_de_bob.id}/terminer")

    assert response.status_code == 409
    assert reservation_de_bob.statut == statut


def test_ac_01_5_reservation_absente_ne_modifie_aucune_donnee(
    client_alice: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client_alice.post("/reservations/999999/terminer")

    assert response.status_code == 404
    assert reservation_de_bob.statut == "active"