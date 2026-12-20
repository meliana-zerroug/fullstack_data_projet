from collections.abc import Iterator
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db, get_image_storage
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.services.image_storage import ImageStorage


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    engine = create_engine(settings.test_database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autoflush=False, autocommit=False)()
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db: Session, image_storage: ImageStorage) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_image_storage] = lambda: image_storage
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def image_storage(tmp_path) -> ImageStorage:
    return ImageStorage(tmp_path / "item-images")


@pytest.fixture
def alice(db: Session) -> User:
    user = User(email="alice@esiee.fr", display_name="Alice", password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def bob(db: Session) -> User:
    user = User(email="bob@esiee.fr", display_name="Bob", password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def carol(db: Session) -> User:
    user = User(email="carol@esiee.fr", display_name="Carol", password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def item_velo(db: Session, alice: User) -> Item:
    """Un vélo qui appartient à Alice."""
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def reservation_de_bob(db: Session, item_velo: Item, bob: User) -> Reservation:
    """Bob a réservé le vélo d'Alice."""
    reservation = Reservation(
        item_id=item_velo.id,
        borrower_id=bob.id,
        date_debut=date(2027, 3, 1),
        date_fin=date(2027, 3, 5),
    )
    db.add(reservation)
    db.flush()
    return reservation


def _bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def client_alice(client: TestClient, alice: User) -> TestClient:
    return TestClient(app, headers=_bearer(alice))


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> TestClient:
    return TestClient(app, headers=_bearer(bob))


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> TestClient:
    return TestClient(app, headers=_bearer(carol))
