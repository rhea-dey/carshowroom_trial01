from unittest.mock import Mock

from app.backend.repositories.setup_repo import setup_repo
from app.backend.services.auth_service import AuthService


class FakeCursor:
    '''FakeCursor is a pretend database cursor. It records the queries it is
       given and returns preset answers.'''

    def __init__(self, database_exists=False, tables=()):
        '''Saves whether the database exists and which tables exist, and starts
           empty logs.'''
        self.database_exists = database_exists
        self.tables = tables
        self.executed = []
        self.executemany_calls = []
        self.closed = False

    def execute(self, query, params=None):
        '''Records the query and its parameters.'''
        self.executed.append((query, params))

    def executemany(self, query, rows):
        '''Records a bulk query and its rows.'''
        self.executemany_calls.append((query, rows))

    def fetchone(self):
        '''Returns a row if the database exists, otherwise None.'''
        return ("existing",) if self.database_exists else None

    def fetchall(self):
        '''Returns the table names as one-item rows.'''
        return [(table,) for table in self.tables]

    def close(self):
        '''Marks the cursor as closed.'''
        self.closed = True


class FakeConnection:
    '''FakeConnection is a pretend database connection. It hands out a fake
       cursor and tracks commits and closing.'''

    def __init__(self, cursor):
        '''Saves the fake cursor and starts with no commits and not closed.'''
        self.fake_cursor = cursor
        self.commits = 0
        self.closed = False

    def cursor(self):
        '''Returns the fake cursor.'''
        return self.fake_cursor

    def commit(self):
        '''Counts one more commit.'''
        self.commits += 1

    def close(self):
        '''Marks the connection as closed.'''
        self.closed = True


def _mock_connections(monkeypatch, *connections):
    '''Makes each database connect call return the next fake connection in
       order.'''
    remaining = iter(connections)
    monkeypatch.setattr(
        setup_repo.mysql.connector,
        "connect",
        lambda **_config: next(remaining),
    )


def _assert_image_rows(cursor, call_index, table_name, expected_filenames):
    '''Checks that the image insert used the right table, file names and PNG
       data.'''
    query, rows = cursor.executemany_calls[call_index]
    assert f"INSERT INTO {table_name}" in query
    assert {row[1] for row in rows} == set(expected_filenames)
    assert all(row[2] == "image/png" and row[3] for row in rows)


def test_setup_skips_when_database_and_tables_exist(monkeypatch):
    '''Checks that setup does nothing when the database and all tables exist.'''
    required_tables = set(setup_repo.TABLE_DEFINITIONS)
    server_connection = FakeConnection(FakeCursor(database_exists=True))
    database_cursor = FakeCursor(
        tables=required_tables,
    )
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is False
    assert database_cursor.executed == [("SHOW TABLES", None)]
    assert not database_cursor.executemany_calls
    assert server_connection.closed
    assert database_connection.closed


def test_setup_creates_missing_tables_on_existing_database(monkeypatch):
    '''Checks that setup adds missing tables and seed data to an existing
       database.'''
    server_connection = FakeConnection(FakeCursor(database_exists=True))
    database_cursor = FakeCursor(tables={"cars"})
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is True
    created_tables = [
        query.split("CREATE TABLE ", 1)[1].split(" ", 1)[0]
        for query, _params in database_cursor.executed
        if "CREATE TABLE " in query
    ]
    assert set(created_tables) == set(setup_repo.TABLE_DEFINITIONS) - {"cars"}
    customer_info_definition = setup_repo.TABLE_DEFINITIONS["customer_info"]
    assert all(
        column in customer_info_definition
        for column in (
            "id",
            "first_name",
            "last_name",
            "email_id",
            "phone_number",
        )
    )
    assert "id INT AUTO_INCREMENT PRIMARY KEY" in customer_info_definition
    assert "UNIQUE KEY uq_customer_info_record" in customer_info_definition
    assert (
        "customizations TEXT NOT NULL"
        in setup_repo.TABLE_DEFINITIONS["orders"]
    )
    assert len(database_cursor.executemany_calls) == 5
    assert "users" in database_cursor.executemany_calls[0][0]
    (
        customer_info_insert,
        customer_info_rows,
    ) = database_cursor.executemany_calls[1]
    assert "INSERT INTO customer_info" in customer_info_insert
    assert customer_info_rows == setup_repo.CUSTOMER_INFO
    order_insert, order_rows = database_cursor.executemany_calls[2]
    assert "orders" in order_insert
    assert "customizations" in order_insert
    assert order_rows == setup_repo.ORDERS
    _assert_image_rows(
        database_cursor,
        3,
        "car_images",
        {
            "01.panther-gls-130.png",
            "02.rockrover-rl.png",
            "03.falcon-x.png",
            "04.quid-z-300.png",
            "05.rlv-minora.png",
            "06.fenty-500.png",
        },
    )
    _assert_image_rows(
        database_cursor,
        4,
        "car_custom_images",
        {
            "01.panther-gls-130-colors.png",
            "02.rockrover-rl-colors.png",
            "03.falcon-x-colors.png",
            "04.quid-z-300-colors.png",
            "05.rlv-minora-colors.png",
            "06.fenty-500-colors.png",
        },
    )
    assert server_connection.closed
    assert database_connection.closed


def test_setup_creates_database_tables_and_seed_data_when_missing(monkeypatch):
    '''Checks that setup creates the database, tables and seed data when
       missing.'''
    server_cursor = FakeCursor()
    database_cursor = FakeCursor()
    server_connection = FakeConnection(server_cursor)
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is True
    assert "CREATE DATABASE" in server_cursor.executed[1][0]
    assert len(database_cursor.executemany_calls) == 6
    car_insert, car_rows = database_cursor.executemany_calls[0]
    assert "description" in car_insert
    assert car_insert.count("%s") == 11
    assert len(car_rows) == 6
    assert all(row[4] and len(row[4]) <= 255 for row in car_rows)
    user_rows = database_cursor.executemany_calls[1][1]
    assert len(user_rows) == 2
    auth_service = AuthService(Mock())
    assert all(
        auth_service._verify_password(plain_text, stored_hash)
        for plain_text, stored_hash in zip(
            ("password123", "password456"),
            (row[1] for row in user_rows),
        )
    )
    assert all(
        row[1] not in ("password123", "password456")
        for row in user_rows
    )
    assert database_cursor.executemany_calls[2][1] == setup_repo.CUSTOMER_INFO
    assert "orders" in database_cursor.executemany_calls[3][0]
    _assert_image_rows(
        database_cursor,
        4,
        "car_images",
        {
            "01.panther-gls-130.png",
            "02.rockrover-rl.png",
            "03.falcon-x.png",
            "04.quid-z-300.png",
            "05.rlv-minora.png",
            "06.fenty-500.png",
        },
    )
    _assert_image_rows(
        database_cursor,
        5,
        "car_custom_images",
        {
            "01.panther-gls-130-colors.png",
            "02.rockrover-rl-colors.png",
            "03.falcon-x-colors.png",
            "04.quid-z-300-colors.png",
            "05.rlv-minora-colors.png",
            "06.fenty-500-colors.png",
        },
    )
    assert server_connection.closed
    assert database_connection.closed
    assert database_connection.commits == 1


def test_setup_does_not_migrate_existing_tables(monkeypatch):
    '''Checks that setup leaves existing tables unchanged.'''
    required_tables = set(setup_repo.TABLE_DEFINITIONS)
    server_connection = FakeConnection(FakeCursor(database_exists=True))
    database_cursor = FakeCursor(tables=required_tables)
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is False
    assert database_cursor.executed == [("SHOW TABLES", None)]
    assert database_connection.commits == 1
