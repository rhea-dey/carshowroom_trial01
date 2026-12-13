import re

import mysql.connector
from mysql.connector import errorcode

from app.backend.repositories.in_memory_repository import InMemoryRepository
from app.backend.repositories.mysql_repository import MySqlRepository
from app.backend.password_utils import hash_password, verify_password
from app.frontend.customer_info_dialog import CustomerInfoDialog
from app.frontend import main_window


class FakeCursor:
    def __init__(
        self,
        fetch_results=(),
        lastrowid=1,
        insert_error=None,
        update_error=None,
    ):
        self.executed = []
        self.fetch_results = list(fetch_results)
        self.lastrowid = lastrowid
        self.insert_error = insert_error
        self.update_error = update_error
        self.closed = False

    def execute(self, query, values):
        self.executed.append((query, values))
        if query.lstrip().startswith("INSERT") and self.insert_error:
            raise self.insert_error
        if query.lstrip().startswith("UPDATE") and self.update_error:
            raise self.update_error

    def fetchone(self):
        return self.fetch_results.pop(0)

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


def test_mysql_repository_persists_customer_info(monkeypatch):
    cursor = FakeCursor(fetch_results=[None], lastrowid=12)
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )

    select_query, _ = cursor.executed[0]
    insert_query, values = cursor.executed[1]
    assert "SELECT id" in select_query
    assert "INSERT INTO customer_info" in insert_query
    assert "(first_name, last_name, email_id, phone_number)" in insert_query
    assert values == ("Alex", "Morgan", "alex@example.com", "555-0101")
    assert result == (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        False,
    )
    assert connection.committed
    assert cursor.closed
    assert connection.closed


def test_mysql_repository_verifies_hashed_login_password(monkeypatch):
    stored_hash = hash_password("password123")
    cursor = FakeCursor(
        fetch_results=[("Rhea Dey", stored_hash), ("Rhea Dey", stored_hash)]
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    assert repository.validate_login("salesrep1", "password123") == "Rhea Dey"
    assert repository.validate_login("salesrep1", "incorrect") is None
    assert cursor.executed == [
        ("SELECT name, password FROM users WHERE username = %s", ("salesrep1",))
    ] * 2
    assert not connection.committed


def test_mysql_repository_reuses_existing_customer_info(monkeypatch):
    cursor = FakeCursor(
        fetch_results=[(12, "Alex", "Morgan", "alex@example.com", "555-0101")]
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )

    assert result == (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        True,
    )
    assert len(cursor.executed) == 1
    assert not connection.committed


def test_mysql_repository_handles_duplicate_insert_race(monkeypatch):
    cursor = FakeCursor(
        fetch_results=[
            None,
            (12, "Alex", "Morgan", "alex@example.com", "555-0101"),
        ],
        insert_error=mysql.connector.IntegrityError(
            "duplicate",
            errno=errorcode.ER_DUP_ENTRY,
        ),
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )

    assert result == (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        True,
    )
    assert connection.rolled_back
    assert not connection.committed


def test_mysql_repository_updates_customer_info(monkeypatch):
    cursor = FakeCursor(
        fetch_results=[
            (12, "Alex", "Morgan", "alex@example.com", "555-0101"),
            None,
        ]
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.update_customer_info(
        12,
        "Alexandra",
        "Morgan",
        "alex@example.com",
        "555-0102",
    )

    update_query, values = cursor.executed[2]
    assert "UPDATE customer_info" in update_query
    assert values == ("Alexandra", "Morgan", "alex@example.com", "555-0102", 12)
    assert result == (
        {
            "id": 12,
            "first_name": "Alexandra",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0102",
        },
        False,
    )
    assert connection.committed


def test_mysql_repository_generates_formatted_booking_id(monkeypatch):
    cursor = FakeCursor(fetch_results=[("exists",)])
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    booking_id = repository.add_booking("12", "CR-101")

    assert re.fullmatch(r"[A-F0-9]{4}(?:-[A-F0-9]{4}){2}", booking_id)
    insert_query, insert_values = cursor.executed[1]
    assert "INSERT INTO orders" in insert_query
    assert insert_values[0] == booking_id
    assert connection.committed


def test_mysql_repository_reuses_another_record_when_update_would_duplicate(monkeypatch):
    cursor = FakeCursor(
        fetch_results=[
            (12, "Alex", "Morgan", "alex@example.com", "555-0101"),
            (13, "Casey", "Jones", "casey@example.com", "555-0103"),
        ]
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.update_customer_info(
        12,
        "Casey",
        "Jones",
        "casey@example.com",
        "555-0103",
    )

    assert result == (
        {
            "id": 13,
            "first_name": "Casey",
            "last_name": "Jones",
            "email_id": "casey@example.com",
            "phone_number": "555-0103",
        },
        True,
    )
    assert len(cursor.executed) == 2
    assert not connection.committed


def test_mysql_repository_handles_duplicate_update_race(monkeypatch):
    cursor = FakeCursor(
        fetch_results=[
            (12, "Alex", "Morgan", "alex@example.com", "555-0101"),
            None,
            (13, "Casey", "Jones", "casey@example.com", "555-0103"),
        ],
        update_error=mysql.connector.IntegrityError(
            "duplicate",
            errno=errorcode.ER_DUP_ENTRY,
        ),
    )
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    result = repository.update_customer_info(
        12,
        "Casey",
        "Jones",
        "casey@example.com",
        "555-0103",
    )

    assert result[0]["id"] == 13
    assert result[1]
    assert connection.rolled_back
    assert not connection.committed


def test_in_memory_repository_stores_customer_info():
    repository = InMemoryRepository()

    first_result = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )
    duplicate_result = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )

    assert first_result == (
        {
            "id": 1,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        False,
    )
    assert duplicate_result == (
        {
            "id": 1,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        True,
    )
    assert repository.customer_info == [
        {
            "id": 1,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        }
    ]


def test_in_memory_repository_updates_customer_info_without_changing_id():
    repository = InMemoryRepository()
    original, _ = repository.add_customer_info(
        "Alex",
        "Morgan",
        "alex@example.com",
        "555-0101",
    )

    updated = repository.update_customer_info(
        int(original["id"]),
        "Alexandra",
        "Morgan",
        "alex@example.com",
        "555-0102",
    )

    assert updated == (
        {
            "id": original["id"],
            "first_name": "Alexandra",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0102",
        },
        False,
    )
    assert len(repository.customer_info) == 1


def test_duplicate_customer_info_is_reused_for_current_session(monkeypatch):
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.customer_info_dialog = None
    main.window = object()
    main.current_customer_info = None
    main.pending_booking_selection = None
    main.customer_info_button = type(
        "Button",
        (),
        {"configure": lambda self, **kwargs: setattr(self, "text", kwargs["text"])},
    )()
    notifications = []
    monkeypatch.setattr(
        main_window.messagebox,
        "showinfo",
        lambda title, message, parent: notifications.append((title, message)),
    )

    saved = main._save_customer_info(
        (
            {
                "id": 12,
                "first_name": "Alex",
                "last_name": "Morgan",
                "email_id": "alex@example.com",
                "phone_number": "555-0101",
            },
            True,
        )
    )

    assert saved
    assert main.current_customer_info == {
        "id": 12,
        "first_name": "Alex",
        "last_name": "Morgan",
        "email_id": "alex@example.com",
        "phone_number": "555-0101",
    }
    assert len(notifications) == 1
    assert "used for this session" in notifications[0][1]
    assert main.customer_info_button.text == "Customer: Alex"


def test_existing_customer_is_updated_and_button_name_changes():
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.customer_info_dialog = None
    main.window = object()
    main.pending_booking_selection = None
    main.current_customer_info = {
        "id": 12,
        "first_name": "Alex",
        "last_name": "Morgan",
        "email_id": "alex@example.com",
        "phone_number": "555-0101",
    }
    main.customer_info_button = type(
        "Button",
        (),
        {"configure": lambda self, **kwargs: setattr(self, "text", kwargs["text"])},
    )()
    updated_record = {
        "id": 12,
        "first_name": "Alexandra",
        "last_name": "Morgan",
        "email_id": "alex@example.com",
        "phone_number": "555-0102",
    }
    saved = main._save_customer_info(
        (updated_record, False),
    )

    assert saved
    assert main.current_customer_info == updated_record
    assert main.customer_info_button.text == "Customer: Alexandra"


def test_customer_info_dialog_opens_with_current_values(monkeypatch):
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.customer_info_dialog = None
    main.window = object()
    main.pending_booking_selection = None
    main.current_customer_info = {
        "id": 12,
        "first_name": "Alex",
        "last_name": "Morgan",
        "email_id": "alex@example.com",
        "phone_number": "555-0101",
    }
    captured = {}

    class DialogStub:
        def __init__(self, parent, on_save, initial_values=None, on_cancel=None):
            captured["initial_values"] = initial_values

    monkeypatch.setattr(main_window, "CustomerInfoDialog", DialogStub)

    main._show_customer_info()

    assert captured["initial_values"] == main.current_customer_info


def test_booking_collects_customer_info_then_uses_its_id(monkeypatch):
    callbacks = []
    booking_calls = []
    shown_pages = []
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.customer_info_dialog = None
    main.current_customer_info = None
    main.pending_booking_selection = None
    main.customer_info_button = None
    main.catalog_frame = object()
    main.workarea = object()
    main.selections = []

    class Window:
        def after_idle(self, callback):
            callbacks.append(callback)

    main.window = Window()
    selection = {
        "car": {"carId": "CR-101"},
        "carColour": "Midnight Blue",
        "seatColour": "Tan",
        "tyreSize": "17 Inch",
    }
    captured_dialog = {}

    class DialogStub:
        def __init__(self, parent, on_save, initial_values=None, on_cancel=None):
            captured_dialog["on_save"] = on_save
            captured_dialog["on_cancel"] = on_cancel

    monkeypatch.setattr(main_window, "CustomerInfoDialog", DialogStub)
    monkeypatch.setattr(
        main_window.backendservice,
        "trigger_booking",
        lambda customer_id, car_id, customizations: (
            booking_calls.append((customer_id, car_id, customizations))
            or {"bookingId": "booking-42"}
        ),
    )
    monkeypatch.setattr(
        main,
        "_display_page",
        lambda page: shown_pages.append(page),
    )
    monkeypatch.setattr(
        main_window,
        "BookingPage",
        lambda *args, **kwargs: "booking page",
    )

    main._book_selection(selection)

    assert main.pending_booking_selection is selection
    assert not booking_calls
    assert captured_dialog["on_save"](
        (
            {
                "id": 42,
                "first_name": "Alex",
                "last_name": "Morgan",
                "email_id": "alex@example.com",
                "phone_number": "555-0101",
            },
            False,
        )
    )
    assert len(callbacks) == 1

    callbacks.pop()()

    assert booking_calls == [
        (
            "42",
            "CR-101",
            {
                "carColour": "Midnight Blue",
                "seatColour": "Tan",
                "tyreSize": "17 Inch",
            },
        )
    ]
    assert shown_pages == ["booking page"]
    assert main.pending_booking_selection is None


def test_back_to_comparison_requires_multiple_selections(monkeypatch):
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.current_customer_info = {
        "id": 42,
        "first_name": "Alex",
        "last_name": "Morgan",
        "phone_number": "555-0101",
    }
    main.workarea = object()
    main.selections = []
    main._display_page = lambda _page: None
    main._show_comparison = lambda: None
    main._show_catalog = lambda: None
    selection = {
        "car": {"carId": "CR-101"},
        "carColour": "Midnight Blue",
        "seatColour": "Tan",
        "tyreSize": "17 Inch",
    }
    booking_page_arguments = []
    monkeypatch.setattr(
        main_window.backendservice,
        "trigger_booking",
        lambda *_args, **_kwargs: {"bookingId": "booking-42"},
    )
    monkeypatch.setattr(
        main_window,
        "BookingPage",
        lambda *args, **kwargs: (
            booking_page_arguments.append(kwargs) or "booking page"
        ),
    )

    for selection_count in (1, 2):
        main.selections = [selection] * selection_count
        main._create_booking(selection)

        assert booking_page_arguments[-1]["customer_id"] == "42"
        assert booking_page_arguments[-1]["customer_name"] == "Alex Morgan"
        assert booking_page_arguments[-1]["customer_phone"] == "555-0101"
        assert booking_page_arguments[-1]["show_back_to_comparison"] is (
            selection_count > 1
        )


class FakeEntry:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


def _dialog_for_submit(on_save):
    dialog = CustomerInfoDialog.__new__(CustomerInfoDialog)
    dialog.entries = {
        "first_name": FakeEntry("Alex"),
        "last_name": FakeEntry("Morgan"),
        "email_id": FakeEntry("alex@example.com"),
        "phone_number": FakeEntry("555-0101"),
    }
    dialog.on_save = on_save
    dialog._persist_customer_info = lambda _values: (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        False,
    )
    dialog.destroyed = False
    dialog.destroy = lambda: setattr(dialog, "destroyed", True)
    return dialog


def test_customer_info_dialog_adds_customer_and_returns_result(monkeypatch):
    dialog = CustomerInfoDialog.__new__(CustomerInfoDialog)
    dialog.initial_values = None
    values = ("Alex", "Morgan", "alex@example.com", "555-0101")
    result = (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0101",
        },
        False,
    )
    calls = []
    monkeypatch.setattr(
        main_window.backendservice,
        "add_customer_info",
        lambda *args: calls.append(args) or result,
    )

    assert dialog._persist_customer_info(values) == result
    assert calls == [values]


def test_customer_info_dialog_updates_existing_customer(monkeypatch):
    dialog = CustomerInfoDialog.__new__(CustomerInfoDialog)
    dialog.initial_values = {"id": 12}
    values = ("Alexandra", "Morgan", "alex@example.com", "555-0102")
    result = (
        {
            "id": 12,
            "first_name": "Alexandra",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "555-0102",
        },
        False,
    )
    calls = []
    monkeypatch.setattr(
        main_window.backendservice,
        "update_customer_info",
        lambda *args: calls.append(args) or result,
    )

    assert dialog._persist_customer_info(values) == result
    assert calls == [(12, *values)]


def test_customer_info_dialog_closes_after_successful_save():
    dialog = _dialog_for_submit(lambda *_values: True)

    dialog._submit()

    assert dialog.destroyed


def test_customer_info_dialog_stays_open_if_save_fails():
    dialog = _dialog_for_submit(lambda *_values: False)

    dialog._submit()

    assert not dialog.destroyed
