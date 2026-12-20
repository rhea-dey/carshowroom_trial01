import pytest

from app.backend.services.auth_service import AuthService, hash_password


class FakeAuthRepository:
    '''FakeAuthRepository is a stand-in for the database. It returns a login
       record we choose and remembers which username was asked for.'''

    def __init__(self, login_info):
        '''Saves the login record to return and starts with no username
           requested.'''
        self.login_info = login_info
        self.requested_username = None

    def access_logindata(self, username):
        '''Remembers the username that was asked for and returns the saved
           login record.'''
        self.requested_username = username
        return self.login_info


def test_auth_service_validates_password_after_loading_user():
    '''Checks that login succeeds after loading the user and checking the
       password.'''
    repository = FakeAuthRepository(
        ("Sales representative", hash_password("password123"))
    )
    service = AuthService(repository)

    assert service.login("salesrep1", "password123") == {"success": True}
    assert repository.requested_username == "salesrep1"


@pytest.mark.parametrize(
    ("login_info", "password"),
    [
        (None, "password123"),
        (("Sales representative", hash_password("password123")), "incorrect"),
    ],
)
def test_auth_service_rejects_missing_user_or_incorrect_password(
    login_info,
    password,
):
    '''Checks that login fails for an unknown user or a wrong password.'''
    service = AuthService(FakeAuthRepository(login_info))

    with pytest.raises(ValueError, match="Login Failure"):
        service.login("salesrep1", password)
