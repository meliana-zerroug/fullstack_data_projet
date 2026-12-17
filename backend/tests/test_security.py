import hashlib

from app.core.security import hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents() -> None:
    assert hash_password("motdepasse-alice") != hash_password("motdepasse-alice")


def test_le_bon_mot_de_passe_est_accepte() -> None:
    stored = hash_password("motdepasse-alice")
    assert verify_password("motdepasse-alice", stored) is True


def test_un_mauvais_mot_de_passe_est_refuse() -> None:
    stored = hash_password("motdepasse-alice")
    assert verify_password("mauvais", stored) is False


def test_un_condensat_malforme_est_refuse_sans_erreur() -> None:
    assert verify_password("nimporte", "x") is False


def test_un_condensat_avec_un_autre_cout_reste_verifiable() -> None:
    salt = bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", b"ancien-mot-de-passe", salt, 1000)
    stored = f"pbkdf2_sha256$1000${salt.hex()}${dk.hex()}"
    assert verify_password("ancien-mot-de-passe", stored) is True