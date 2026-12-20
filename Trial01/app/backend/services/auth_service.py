import hashlib
import secrets

from app.backend.repositories.mysql_repository import MySqlRepository

class AuthService:
    '''AuthService handles logging in. It looks up the user's saved login
    data in the database and checks that the typed password matches.'''

    def __init__(self, repository: MySqlRepository):
        '''Saves the database repository so the service can look up users.'''
        self.repository = repository

    def login(self, username: str, password: str) -> dict[str, bool | str]:
        '''Checks the username and password, and raises an error if wrong.'''
        login_info = self.repository.access_logindata(username)
        if login_info is None:
            raise ValueError("Login Failure")
        if not self._verify_password(password, login_info[1]):
            raise ValueError("Login Failure")
        return {"success": True}

    def _verify_password(self, password: str, stored_hash: str) -> bool:
        '''Returns True if the typed password matches the saved hash.'''
        if "$" not in stored_hash:
            return False
        salt, expected_hash = stored_hash.split("$", 1)
        return _hash_with_salt(password, salt) == expected_hash

def _hash_with_salt(password: str, salt: str) -> str:
    '''Mixes the password with the salt and scrambles it using SHA-256.'''
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100_000,
    ).hex()

def hash_password(password: str) -> str:
    '''Turns a password into a hash with a random salt placed in front.'''
    salt = secrets.token_hex(16)
    return f"{salt}${_hash_with_salt(password, salt)}"