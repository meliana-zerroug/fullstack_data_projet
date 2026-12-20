from app.core.exceptions import AccesRefuse
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserDisplayNameUpdate, UserPasswordUpdate


class ProfileService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def modifier_nom(self, user: User, data: UserDisplayNameUpdate) -> User:
        user.display_name = data.display_name
        return self.users.update(user)

    def changer_mot_de_passe(self, user: User, data: UserPasswordUpdate) -> User:
        if not verify_password(data.current_password, user.password_hash):
            raise AccesRefuse("L'ancien mot de passe est incorrect.")
        user.password_hash = hash_password(data.new_password)
        return self.users.update(user)
