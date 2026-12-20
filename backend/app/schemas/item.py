from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field
from app.core.config import settings
from app.schemas.user import UserPublic

class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    disponible: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    disponible: bool | None = None


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    owner: UserPublic
    image_key: str | None = Field(default=None, exclude=True)

    @computed_field
    @property
    def image_url(self) -> str:
        base_url = settings.public_media_base_url.rstrip("/")
        image_key = self.image_key or "placeholder"
        return f"{base_url}/media/{image_key}"

    @computed_field
    @property
    def has_image(self) -> bool:
        return self.image_key is not None