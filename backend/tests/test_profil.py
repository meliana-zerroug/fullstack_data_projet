import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.exceptions import AccesRefuse
from app.core.security import hash_password, verify_password
from app.models.item import Item
from app.models.user import User
from app.schemas.user import UserDisplayNameUpdate, UserPasswordUpdate
from app.services.profile import ProfileService


class FakeUserRepository:
    def __init__(self) -> None:
        self.updated_user: User | None = None

    def update(self, user: User) -> User:
        self.updated_user = user
        return user


def test_profil_ac_01_1_service_enregistre_nom_affiche() -> None:
    user = User(email="alice@esiee.fr", display_name="Alice", password_hash="x")
    users = FakeUserRepository()
    service = ProfileService(users)

    updated_user = service.modifier_nom(
        user, UserDisplayNameUpdate(display_name="Alice Dupont")
    )

    assert updated_user.display_name == "Alice Dupont"
    assert users.updated_user is user


@pytest.mark.parametrize(
    "display_name",
    ["", "A", "A" * 81],
    ids=["vide", "trop-court", "trop-long"],
)
def test_profil_ac_01_3_schema_refuse_nom_invalide(display_name: str) -> None:
    with pytest.raises(ValidationError):
        UserDisplayNameUpdate(display_name=display_name)


def test_profil_ac_02_1_service_remplace_mot_de_passe() -> None:
    user = User(
        email="alice@esiee.fr",
        display_name="Alice",
        password_hash=hash_password("ancien-mot-de-passe"),
    )
    users = FakeUserRepository()
    service = ProfileService(users)

    updated_user = service.changer_mot_de_passe(
        user,
        UserPasswordUpdate(
            current_password="ancien-mot-de-passe",
            new_password="nouveau-mot-de-passe",
        ),
    )

    assert updated_user is user
    assert verify_password("nouveau-mot-de-passe", user.password_hash)
    assert not verify_password("ancien-mot-de-passe", user.password_hash)
    assert users.updated_user is user


def test_profil_ac_02_3_service_refuse_ancien_incorrect() -> None:
    password_hash = hash_password("ancien-mot-de-passe")
    user = User(
        email="alice@esiee.fr",
        display_name="Alice",
        password_hash=password_hash,
    )
    users = FakeUserRepository()
    service = ProfileService(users)

    with pytest.raises(AccesRefuse):
        service.changer_mot_de_passe(
            user,
            UserPasswordUpdate(
                current_password="mauvais-mot-de-passe",
                new_password="nouveau-mot-de-passe",
            ),
        )

    assert user.password_hash == password_hash
    assert users.updated_user is None


@pytest.mark.parametrize(
    "new_password",
    ["court", "m" * 129],
    ids=["trop-court", "trop-long"],
)
def test_profil_ac_02_4_schema_refuse_nouveau_mot_de_passe_hors_limites(
    new_password: str,
) -> None:
    with pytest.raises(ValidationError):
        UserPasswordUpdate(
            current_password="ancien-mot-de-passe",
            new_password=new_password,
        )


def test_profil_ac_02_5_schema_refuse_mot_de_passe_identique() -> None:
    with pytest.raises(ValidationError):
        UserPasswordUpdate(
            current_password="ancien-mot-de-passe",
            new_password="ancien-mot-de-passe",
        )


def test_profil_ac_01_1_api_affiche_nom_sur_profil_et_owner_annonce(
    client_alice: TestClient, alice: User, item_velo: Item
) -> None:
    response = client_alice.patch(
        "/auth/me", json={"display_name": "Alice Dupont"}
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Alice Dupont"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    assert client_alice.get("/auth/me").json()["display_name"] == "Alice Dupont"
    assert (
        client_alice.get(f"/items/{item_velo.id}").json()["owner"]["display_name"]
        == "Alice Dupont"
    )


def test_profil_ac_01_2_api_refuse_anonyme_nom(
    client: TestClient, alice: User
) -> None:
    response = client.patch("/auth/me", json={"display_name": "Autre nom"})

    assert response.status_code == 401
    assert alice.display_name == "Alice"


@pytest.mark.parametrize(
    "display_name",
    ["", "A", "A" * 81],
    ids=["vide", "trop-court", "trop-long"],
)
def test_profil_ac_01_3_api_refuse_nom_invalide(
    client_alice: TestClient, alice: User, display_name: str
) -> None:
    response = client_alice.patch(
        "/auth/me", json={"display_name": display_name}
    )

    assert response.status_code == 422
    assert alice.display_name == "Alice"


def test_profil_ac_02_1_api_nouveau_valide_ancien_invalide(
    client_alice: TestClient, alice: User
) -> None:
    alice.password_hash = hash_password("ancien-mot-de-passe")
    response = client_alice.put(
        "/auth/me/password",
        json={
            "current_password": "ancien-mot-de-passe",
            "new_password": "nouveau-mot-de-passe",
        },
    )

    assert response.status_code == 200
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    assert (
        client_alice.post(
            "/auth/login",
            data={
                "username": alice.email,
                "password": "nouveau-mot-de-passe",
            },
        ).status_code
        == 200
    )
    assert (
        client_alice.post(
            "/auth/login",
            data={
                "username": alice.email,
                "password": "ancien-mot-de-passe",
            },
        ).status_code
        == 401
    )


def test_profil_ac_02_2_api_refuse_anonyme_mot_de_passe(
    client: TestClient,
) -> None:
    response = client.put(
        "/auth/me/password",
        json={
            "current_password": "ancien-mot-de-passe",
            "new_password": "nouveau-mot-de-passe",
        },
    )

    assert response.status_code == 401


def test_profil_ac_02_3_api_ancien_incorrect_ne_modifie_pas(
    client_alice: TestClient, alice: User
) -> None:
    alice.password_hash = hash_password("ancien-mot-de-passe")
    response = client_alice.put(
        "/auth/me/password",
        json={
            "current_password": "mauvais-mot-de-passe",
            "new_password": "nouveau-mot-de-passe",
        },
    )

    assert response.status_code == 403
    assert verify_password("ancien-mot-de-passe", alice.password_hash)
    assert not verify_password("nouveau-mot-de-passe", alice.password_hash)


@pytest.mark.parametrize(
    "new_password",
    ["court", "m" * 129],
    ids=["trop-court", "trop-long"],
)
def test_profil_ac_02_4_api_refuse_nouveau_hors_limites(
    client_alice: TestClient, alice: User, new_password: str
) -> None:
    alice.password_hash = hash_password("ancien-mot-de-passe")
    response = client_alice.put(
        "/auth/me/password",
        json={
            "current_password": "ancien-mot-de-passe",
            "new_password": new_password,
        },
    )

    assert response.status_code == 422
    assert verify_password("ancien-mot-de-passe", alice.password_hash)


def test_profil_ac_02_5_api_refuse_nouveau_identique(
    client_alice: TestClient, alice: User
) -> None:
    alice.password_hash = hash_password("ancien-mot-de-passe")
    response = client_alice.put(
        "/auth/me/password",
        json={
            "current_password": "ancien-mot-de-passe",
            "new_password": "ancien-mot-de-passe",
        },
    )

    assert response.status_code == 422
    assert verify_password("ancien-mot-de-passe", alice.password_hash)

def test_profil_securite_refuse_id_dans_le_corps(
    client_alice: TestClient, alice: User, bob: User
) -> None:
    response = client_alice.patch(
        "/auth/me", json={"display_name": "Pirate", "id": bob.id}
    )
    assert response.status_code == 422
    assert alice.display_name == "Alice"
    assert bob.display_name == "Bob"

    response = client_alice.put(
        "/auth/me/password",
        json={
            "current_password": "x",
            "new_password": "nouveau-mot-de-passe",
            "user_id": bob.id,
        },
    )
    assert response.status_code == 422