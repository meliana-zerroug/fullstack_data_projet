import pytest
from fastapi.testclient import TestClient

from app.models.user import User

MOT_DE_PASSE = "motdepasse-alice"


@pytest.fixture
def compte_alice(client: TestClient) -> dict:
    """Une vraie inscription, avec un vrai mot de passe haché."""
    response = client.post(
        "/auth/register",
        json={"email": "alice@esiee.fr", "password": MOT_DE_PASSE, "display_name": "Alice"},
    )
    assert response.status_code == 201
    return response.json()


def test_inscription_ne_renvoie_pas_le_mot_de_passe(compte_alice: dict) -> None:
    assert "password" not in compte_alice
    assert "password_hash" not in compte_alice


def test_inscription_email_deja_utilise(client: TestClient, compte_alice: dict) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "alice@esiee.fr", "password": "un-autre-mot-de-passe", "display_name": "Alice 2"},
    )
    assert response.status_code == 409


def test_login_reussi(client: TestClient, compte_alice: dict) -> None:
    response = client.post("/auth/login", data={"username": "alice@esiee.fr", "password": MOT_DE_PASSE})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


@pytest.mark.parametrize(
    ("email", "password"),
    [
        pytest.param("alice@esiee.fr", "mauvais-mot-de-passe", id="mauvais-mot-de-passe"),
        pytest.param("personne@esiee.fr", MOT_DE_PASSE, id="email-inexistant"),
    ],
)
def test_login_echoue_toujours_de_la_meme_facon(
    client: TestClient, compte_alice: dict, email: str, password: str
) -> None:
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 401
    assert response.json() == {"detail": "Email ou mot de passe incorrect"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_me_anonyme(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def test_me_avec_un_faux_jeton(client: TestClient) -> None:
    response = client.get("/auth/me", headers={"Authorization": "Bearer nimportequoi"})
    assert response.status_code == 401


def test_me_connecte(client_alice: TestClient, alice: User) -> None:
    response = client_alice.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["email"] == alice.email