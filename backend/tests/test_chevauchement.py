from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import ConflitReservation, RessourceIntrouvable
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.schemas.reservation import ReservationCreate
from app.services.reservation import ReservationService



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
def velo(db: Session, alice: User) -> Item:
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def reservation_existante(db: Session, velo: Item, alice: User) -> Reservation:
    """Alice a réservé le vélo du 10 au 15 janvier."""
    reservation = Reservation(
        item_id=velo.id,
        borrower_id=alice.id,
        date_debut=date(2027, 1, 10),
        date_fin=date(2027, 1, 15),
    )
    db.add(reservation)
    db.flush()
    return reservation


@pytest.fixture
def service(db: Session) -> ReservationService:
    return ReservationService(
        ReservationRepository(db), ItemRepository(db), UserRepository(db)
    )


def demande(item: Item, debut: str, fin: str) -> ReservationCreate:
    return ReservationCreate(
        item_id=item.id,
        date_debut=date.fromisoformat(debut),
        date_fin=date.fromisoformat(fin),
    )



@pytest.mark.parametrize(
    ("debut", "fin", "conflit"),
    [
        pytest.param("2027-01-05", "2027-01-08", False, id="avant"),
        pytest.param("2027-01-17", "2027-01-20", False, id="apres"),
        pytest.param("2027-01-08", "2027-01-12", True, id="chevauchement-debut"),
        pytest.param("2027-01-13", "2027-01-18", True, id="chevauchement-fin"),
        pytest.param("2027-01-08", "2027-01-18", True, id="englobant"),
        pytest.param("2027-01-11", "2027-01-13", True, id="inclus"),
        pytest.param("2027-01-05", "2027-01-10", False, id="jointif-avant"),
        pytest.param("2027-01-15", "2027-01-20", False, id="jointif-apres"),
    ],
)
def test_detection_chevauchement(
    service: ReservationService,
    reservation_existante: Reservation,
    velo: Item,
    bob: User,
    debut: str,
    fin: str,
    conflit: bool,
) -> None:
    if conflit:
        with pytest.raises(ConflitReservation):
            service.creer(demande(velo, debut, fin), borrower_id=bob.id)
    else:
        reservation = service.creer(demande(velo, debut, fin), borrower_id=bob.id)
        assert reservation.statut == "active"



def test_une_reservation_annulee_ne_bloque_pas_le_creneau(
    service: ReservationService,
    reservation_existante: Reservation,
    velo: Item,
    alice: User,
    bob: User,
) -> None:
    service.annuler(reservation_existante.id, current_user_id=alice.id)
    reservation = service.creer(demande(velo, "2027-01-10", "2027-01-15"), borrower_id=bob.id)
    assert reservation.statut == "active"


def test_item_indisponible(service: ReservationService, velo: Item, bob: User) -> None:
    velo.disponible = False
    with pytest.raises(ConflitReservation):
        service.creer(demande(velo, "2027-02-01", "2027-02-03"), borrower_id=bob.id)


def test_item_introuvable(service: ReservationService, bob: User) -> None:
    with pytest.raises(RessourceIntrouvable):
        service.creer(
            ReservationCreate(item_id=999, date_debut=date(2027, 2, 1), date_fin=date(2027, 2, 3)),
            borrower_id=bob.id,
        )


def test_annuler_deux_fois(
    service: ReservationService, reservation_existante: Reservation, alice: User
) -> None:
    service.annuler(reservation_existante.id, current_user_id=alice.id)
    with pytest.raises(ConflitReservation):
        service.annuler(reservation_existante.id, current_user_id=alice.id)