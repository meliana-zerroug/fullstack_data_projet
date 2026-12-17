from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User


@pytest.mark.parametrize(
    "payload",
    [
        {"note": 5},
        {"note": 4, "commentaire": "Matériel conforme."},
    ],
)
def test_ac_02_1_emprunteur_publie_note_et_commentaire_facultatif(
    client_bob: TestClient,
    reservation_de_bob: Reservation,
    payload: dict[str, object],
) -> None:
    reservation_de_bob.statut = "terminee"

    response = client_bob.post(
        f"/reservations/{reservation_de_bob.id}/avis", json=payload
    )

    assert response.status_code == 201
    assert response.json()["reservation_id"] == reservation_de_bob.id
    assert response.json()["note"] == payload["note"]
    assert response.json()["commentaire"] == payload.get("commentaire")


def test_ac_02_2_anonyme_ne_peut_pas_publier_avis(
    client: TestClient, reservation_de_bob: Reservation
) -> None:
    response = client.post(
        f"/reservations/{reservation_de_bob.id}/avis", json={"note": 5}
    )

    assert response.status_code == 401


def test_ac_02_3_preteur_et_tiers_ne_peuvent_pas_publier_avis(
    client_alice: TestClient,
    client_carol: TestClient,
    reservation_de_bob: Reservation,
) -> None:
    reservation_de_bob.statut = "terminee"
    url = f"/reservations/{reservation_de_bob.id}/avis"

    assert client_alice.post(url, json={"note": 5}).status_code == 403
    assert client_carol.post(url, json={"note": 5}).status_code == 403


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_4_reservation_active_ou_annulee_refuse_avis(
    client_bob: TestClient, reservation_de_bob: Reservation, statut: str, db: Session
) -> None:
    reservation_de_bob.statut = statut

    response = client_bob.post(
        f"/reservations/{reservation_de_bob.id}/avis", json={"note": 5}
    )

    assert response.status_code == 409
    assert db.scalar(
        select(Avis).where(Avis.reservation_id == reservation_de_bob.id)
    ) is None


def test_ac_02_5_second_avis_ne_remplace_pas_le_premier(
    client_bob: TestClient, reservation_de_bob: Reservation, db: Session
) -> None:
    reservation_de_bob.statut = "terminee"
    url = f"/reservations/{reservation_de_bob.id}/avis"
    first = client_bob.post(url, json={"note": 3, "commentaire": "Premier avis"})

    second = client_bob.post(url, json={"note": 5, "commentaire": "Second avis"})

    assert first.status_code == 201
    assert second.status_code == 409
    avis = db.scalar(select(Avis).where(Avis.reservation_id == reservation_de_bob.id))
    assert avis is not None
    assert avis.note == 3
    assert avis.commentaire == "Premier avis"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"note": 3.0},
        {"note": 0},
        {"note": 6},
        {"note": 5, "commentaire": "x" * 1001},
        {"note": 5, "borrower_id": 123},
    ],
)
def test_ac_02_6_champs_avis_invalides_sont_refuses(
    client_bob: TestClient, reservation_de_bob: Reservation, payload: dict[str, object]
) -> None:
    reservation_de_bob.statut = "terminee"

    response = client_bob.post(
        f"/reservations/{reservation_de_bob.id}/avis", json=payload
    )

    assert response.status_code == 422


def test_ac_02_7_reservation_absente_refuse_avis(client_bob: TestClient) -> None:
    response = client_bob.post("/reservations/999999/avis", json={"note": 5})

    assert response.status_code == 404


def test_ac_02_8_avis_publie_ne_peut_pas_etre_modifie_ou_supprime(
    client_bob: TestClient, reservation_de_bob: Reservation, db: Session
) -> None:
    reservation_de_bob.statut = "terminee"
    url = f"/reservations/{reservation_de_bob.id}/avis"
    published = client_bob.post(url, json={"note": 4, "commentaire": "Stable"})
    avis_id = published.json()["id"]

    assert client_bob.put(url, json={"note": 1}).status_code == 405
    assert client_bob.patch(url, json={"note": 1}).status_code == 405
    assert client_bob.delete(url).status_code == 405

    avis = db.get(Avis, avis_id)
    assert avis is not None
    assert avis.note == 4
    assert avis.commentaire == "Stable"


def test_ac_03_1_reputation_agrege_les_avis_de_tous_les_objets_du_preteur(
    client: TestClient,
    db: Session,
    alice: User,
    bob: User,
    carol: User,
    item_velo: Item,
) -> None:
    item_second = Item(
        owner_id=alice.id,
        titre="Deuxième objet",
        tarif_jour=Decimal("10.00"),
    )
    item_autre_preteur = Item(
        owner_id=carol.id,
        titre="Objet de Carol",
        tarif_jour=Decimal("10.00"),
    )
    db.add_all([item_second, item_autre_preteur])
    db.flush()

    for item_id, note in [
        (item_velo.id, 5),
        (item_velo.id, 4),
        (item_second.id, 4),
        (item_autre_preteur.id, 1),
    ]:
        reservation = Reservation(
            item_id=item_id,
            borrower_id=bob.id,
            date_debut=date(2027, 3, 1),
            date_fin=date(2027, 3, 5),
            statut="terminee",
        )
        db.add(reservation)
        db.flush()
        db.add(Avis(reservation_id=reservation.id, note=note, commentaire="privé"))
    db.flush()

    response = client.get(f"/items/{item_velo.id}/reputation")

    assert response.status_code == 200
    assert response.json() == {"note_moyenne": 4.3, "nombre_avis": 3}


def test_ac_03_2_sans_avis_aucune_moyenne_n_est_affichee(
    client: TestClient, item_velo: Item
) -> None:
    response = client.get(f"/items/{item_velo.id}/reputation")

    assert response.status_code == 200
    assert response.json() == {"note_moyenne": None, "nombre_avis": 0}


def test_reputation_item_absent_retourne_404(client: TestClient) -> None:
    response = client.get("/items/999999/reputation")

    assert response.status_code == 404
