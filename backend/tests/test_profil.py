import pytest
from pydantic import ValidationError

from app.core.exceptions import AccesRefuse
from app.core.security import hash_password, verify_password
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
