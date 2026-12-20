import re

import mysql.connector
from mysql.connector import errorcode

from app.backend.repositories.mysql_repository import MySqlRepository
from app.backend.services.auth_service import hash_password
from app.backend.services.customer_info_service import CustomerInfoService
from app.frontend.customer_info_dialog import CustomerInfoDialog
from app.frontend import customer_info_dialog, main_window


class FakeCursor:
    '''FakeCursor is a pretend database cursor. It records the queries it is
       given, returns preset rows and can raise a chosen error.'''

    def __init__(
        self,
        fetch_results=(),
        lastrowid=1,
        insert_error=None,
        update_error=None,
    ):
        '''Saves the preset rows and errors and starts with an empty query log.'''
        self.executed = []
        self.fetch_results = list(fetch_results)
        self.lastrowid = lastrowid
        self.insert_error = insert_error
        self.update_error = update_error
        self.closed = False

    def execute(self, query, values):
        '''Records the query and raises the chosen error for an insert or
           update.'''
        self.executed.append((query, values))
        if query.lstrip().startswith("INSERT") and self.insert_error:
            raise self.insert_error
        if query.lstrip().startswith("UPDATE") and self.update_error:
            raise self.update_error

    def fetchone(self):
        '''Returns the next preset row.'''
        return self.fetch_results.pop(0)

    def close(self):
        '''Marks the cursor as closed.'''
        self.closed = True


class FakeConnection:
    '''FakeConnection is a pretend database connection. It hands out a fake
       cursor and tracks commits, rollbacks and closing.'''

    def __init__(self, cursor):
        '''Saves the fake cursor and starts with nothing committed or closed.'''
        self.fake_cursor = cursor
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self):
        '''Returns the fake cursor.'''
        return self.fake_cursor

    def commit(self):
        '''Marks the connection as committed.'''
        self.committed = True

    def rollback(self):
        '''Marks the connection as rolled back.'''
        self.rolled_back = True

    def close(self):
        '''Marks the connection as closed.'''
        self.closed = True


def test_mysql_repository_persists_customer_info(monkeypatch):
    '''Checks that a new customer is inserted, saved and reported as new.'''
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


def test_customer_info_service_delegates_add_and_update_to_repository(monkeypatch):
    '''Checks that the service passes add and update requests to the
       repository.'''
    repository = MySqlRepository.__new__(MySqlRepository)
    calls = []
    add_result = ({"id": 12, "first_name": "Alex"}, False)
    update_result = ({"id": 12, "first_name": "Alexandra"}, False)
    monkeypatch.setattr(
        repository,
        "add_customer_info",
        lambda *values: calls.append(("add", values)) or add_result,
    )
    monkeypatch.setattr(
        repository,
        "update_customer_info",
        lambda *values: calls.append(("update", values)) or update_result,
    )
    service = CustomerInfoService(repository)
    values = ("Alex", "Morgan", "alex@example.com", "555-0101")

    assert service.add_customer_info(*values) == add_result
    assert service.update_customer_info(12, *values) == update_result
    assert calls == [
        ("add", values),
        ("update", (12, *values)),
    ]


def test_mysql_repository_reads_login_information_by_username(monkeypatch):
    '''Checks that login details are read from the database by username.'''
    stored_hash = hash_password("password123")
    cursor = FakeCursor(fetch_results=[("Rhea Dey", stored_hash)])
    connection = FakeConnection(cursor)
    repository = MySqlRepository.__new__(MySqlRepository)
    monkeypatch.setattr(repository, "_connect", lambda: connection)

    assert repository.access_logindata("salesrep1") == ("Rhea Dey", stored_hash)
    assert cursor.executed == [
        ("SELECT name, password FROM users WHERE username = %s", ("salesrep1",))
    ]
    assert not connection.committed
    assert cursor.closed
    assert connection.closed


def test_mysql_repository_reuses_existing_customer_info(monkeypatch):
    '''Checks that an existing customer record is reused instead of added
       again.'''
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
    '''Checks that a duplicate insert at the same moment reuses the existing
       record.'''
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
    '''Checks that updating a customer saves the new details.'''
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
    '''Checks that a new booking gets an id in the XXXX-XXXX-XXXX format.'''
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


def test_mysql_repository_reuses_matching_record_on_duplicate_update(
    monkeypatch,
):
    '''Checks that an update matching another customer reuses that customer's
       record.'''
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
    '''Checks that a duplicate update at the same moment reuses the existing
       record.'''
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


def test_duplicate_customer_info_is_reused_for_current_session(monkeypatch):
    '''Checks that a reused customer is kept for the session and the user is
       told.'''
    main = main_window.MainWindow.__new__(main_window.MainWindow)
    main.customer_info_dialog = None
    main.window = object()
    main.current_customer_info = None
    main.pending_booking_selection = None
    def configure_button(self, **kwargs):
        '''Saves the button text, standing in for changing the real button.'''
        self.text = kwargs["text"]

    main.customer_info_button = type(
        "Button",
        (),
        {"configure": configure_button},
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
    '''Checks that updating a customer changes the stored details and button
       name.'''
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
    def configure_button(self, **kwargs):
        '''Saves the button text, standing in for changing the real button.'''
        self.text = kwargs["text"]

    main.customer_info_button = type(
        "Button",
        (),
        {"configure": configure_button},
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
    '''Checks that the customer info dialog opens with the current customer's
       values.'''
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
        '''DialogStub is a pretend customer info dialog that only remembers the
           starting values it was given.'''

        def __init__(
            self,
            parent,
            on_save,
            initial_values=None,
            on_cancel=None,
        ):
            '''Saves the starting values so the test can check them.'''
            captured["initial_values"] = initial_values

    monkeypatch.setattr(main_window, "CustomerInfoDialog", DialogStub)

    main._show_customer_info()

    assert captured["initial_values"] == main.current_customer_info


def test_booking_collects_customer_info_then_uses_its_id(monkeypatch):
    '''Checks that booking asks for customer info first and then books with its
       id.'''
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
        '''Window is a pretend main window that stores callbacks instead of
           running them.'''

        def after_idle(self, callback):
            '''Saves the callback so the test can run it later.'''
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
        '''DialogStub is a pretend customer info dialog that only remembers the
           save and cancel callbacks it was given.'''

        def __init__(
            self,
            parent,
            on_save,
            initial_values=None,
            on_cancel=None,
        ):
            '''Saves the save and cancel callbacks so the test can call them.'''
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
    '''Checks that the back to comparison option shows only with several
       selections.'''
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
    '''FakeEntry is a pretend text box that holds a value and can read or clear
       it.'''

    def __init__(self, value):
        '''Saves the starting text value.'''
        self.value = value

    def get(self):
        '''Returns the current text value.'''
        return self.value

    def delete(self, _first, _last):
        '''Clears the text value.'''
        self.value = ""


class FakeWidget:
    '''FakeWidget is a pretend widget that remembers the options it is
       configured with.'''

    def __init__(self):
        '''Starts with no saved options.'''
        self.options = {}

    def configure(self, **options):
        '''Saves the given options.'''
        self.options.update(options)


def _dialog_for_submit(on_save):
    '''Builds a customer info dialog with fake fields so submit can be tested.'''
    dialog = CustomerInfoDialog.__new__(CustomerInfoDialog)
    dialog._clear_after_error = set()
    dialog.entries = {
        "first_name": FakeEntry("Alex"),
        "last_name": FakeEntry("Morgan"),
        "email_id": FakeEntry("alex@example.com"),
        "phone_number": FakeEntry("5550101234"),
    }
    dialog.ok_button = FakeWidget()
    dialog.on_save = on_save
    dialog._persist_customer_info = lambda _values: (
        {
            "id": 12,
            "first_name": "Alex",
            "last_name": "Morgan",
            "email_id": "alex@example.com",
            "phone_number": "5550101234",
        },
        False,
    )
    dialog.destroyed = False
    dialog.destroy = lambda: setattr(dialog, "destroyed", True)
    return dialog


def test_customer_info_dialog_adds_customer_and_returns_result(monkeypatch):
    '''Checks that the dialog adds a new customer and returns the result.'''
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
    '''Checks that the dialog updates an existing customer and returns the
       result.'''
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
    '''Checks that the dialog closes after a successful save.'''
    dialog = _dialog_for_submit(lambda *_values: True)

    dialog._submit()

    assert dialog.destroyed


def test_customer_info_dialog_stays_open_if_save_fails():
    '''Checks that the dialog stays open when saving fails.'''
    dialog = _dialog_for_submit(lambda *_values: False)

    dialog._submit()

    assert not dialog.destroyed


def test_customer_info_dialog_starts_disabled_and_enables_for_valid_values():
    '''Checks that the OK button turns on when all the values are valid.'''
    dialog = _dialog_for_submit(lambda *_values: True)
    dialog.ok_button.configure(state="disabled")

    assert dialog._update_ok_button()
    assert dialog.ok_button.options["state"] == "normal"


def test_customer_info_dialog_keeps_ok_disabled_for_invalid_contact_values():
    '''Checks that the OK button stays off for a bad email or phone number.'''
    dialog = _dialog_for_submit(lambda *_values: True)
    dialog.entries["email_id"].value = "invalid-email"

    assert not dialog._update_ok_button()
    assert dialog.ok_button.options["state"] == "disabled"

    dialog.entries["email_id"].value = "alex@example.com"
    dialog.entries["phone_number"].value = "123456789"

    assert not dialog._update_ok_button()
    assert dialog.ok_button.options["state"] == "disabled"


def test_email_error_popup_clears_value_on_focus_in(monkeypatch):
    '''Checks that a bad email shows a warning and clears when the field is
       clicked.'''
    dialog = _dialog_for_submit(lambda *_values: True)
    dialog.entries["email_id"].value = "invalid-email"
    warnings = []
    monkeypatch.setattr(
        customer_info_dialog.messagebox,
        "showwarning",
        lambda *args, **kwargs: warnings.append((args, kwargs)),
    )

    dialog._validate_email_id()

    assert len(warnings) == 1
    assert "Email format is incorrect" in warnings[0][0][1]
    assert "email_id" in dialog._clear_after_error

    dialog._clear_field_after_error("email_id")

    assert dialog.entries["email_id"].get() == ""


def test_phone_error_popup_clears_value_on_focus_in(monkeypatch):
    '''Checks that a bad phone number shows a warning and clears when the field
       is clicked.'''
    dialog = _dialog_for_submit(lambda *_values: True)
    dialog.entries["phone_number"].value = "123456789"
    warnings = []
    monkeypatch.setattr(
        customer_info_dialog.messagebox,
        "showwarning",
        lambda *args, **kwargs: warnings.append((args, kwargs)),
    )

    dialog._validate_phone_number()

    assert len(warnings) == 1
    assert "10 digits" in warnings[0][0][1]
    assert "phone_number" in dialog._clear_after_error

    dialog._clear_field_after_error("phone_number")

    assert dialog.entries["phone_number"].get() == ""


def test_customer_info_dialog_phone_entry_allows_only_ten_ascii_digits():
    '''Checks that the phone box accepts at most ten digits and nothing else.'''
    assert CustomerInfoDialog._is_allowed_phone_edit("")
    assert CustomerInfoDialog._is_allowed_phone_edit("0123456789")
    assert not CustomerInfoDialog._is_allowed_phone_edit("12345678901")
    assert not CustomerInfoDialog._is_allowed_phone_edit("123456789a")
