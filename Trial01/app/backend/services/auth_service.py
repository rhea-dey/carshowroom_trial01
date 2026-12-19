import hashlib
import hmac
import secrets

from app.backend.repositories.mysql_repository import MySqlRepository

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 600_000
_SALT_BYTES = 16
_HASH_BYTES = 32


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(_SALT_BYTES)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _ITERATIONS,
        dklen=_HASH_BYTES,
    )
    return f"{_ALGORITHM}${_ITERATIONS}${salt.hex()}${password_hash.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        (
            algorithm,
            iteration_text,
            salt_text,
            expected_hash_text,
        ) = stored_hash.split("$")
        iterations = int(iteration_text)
        salt = bytes.fromhex(salt_text)
        expected_hash = bytes.fromhex(expected_hash_text)
    except ValueError:
        return False

    if (
        algorithm != _ALGORITHM
        or not 100_000 <= iterations <= 1_000_000
        or len(salt) != _SALT_BYTES
        or len(expected_hash) != _HASH_BYTES
    ):
        return False

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=_HASH_BYTES,
    )
    return hmac.compare_digest(actual_hash, expected_hash)

class AuthService:
    def __init__(self, repository: MySqlRepository):
        self.repository = repository

    def login(self, username: str, password: str) -> dict[str, bool | str]:
        login_info = self.repository.access_logindata(username)
        if login_info is None or not verify_password(password, login_info[1]):
            raise ValueError("Login Failure")
        return {"success": True}