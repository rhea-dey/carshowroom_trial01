import pytest

from app.backend.services.auth_service import AuthService, hash_password


class FakeAuthRepository:
    def __init__(self, login_info):
        self.login_info = login_info
        self.requested_username = None

    def access_logindata(self, username):
        self.requested_username = username
        return self.login_info


def test_auth_service_validates_password_after_loading_user():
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
    service = AuthService(FakeAuthRepository(login_info))

    with pytest.raises(ValueError, match="Login Failure"):
        service.login("salesrep1", password)
