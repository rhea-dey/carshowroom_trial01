from app.backend.repositories.setup_repo import setup_repo


class FakeCursor:
    def __init__(self, database_exists=False, tables=(), indexes=()):
        self.database_exists = database_exists
        self.tables = tables
        self.indexes = indexes
        self.executed = []
        self.executemany_calls = []
        self.closed = False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def executemany(self, query, rows):
        self.executemany_calls.append((query, rows))

    def fetchone(self):
        return ("existing",) if self.database_exists else None

    def fetchall(self):
        if self.executed and self.executed[-1][0] == "SHOW INDEX FROM customer_info":
            return [
                ("customer_info", 0, index_name, 1)
                for index_name in self.indexes
            ]
        return [(table,) for table in self.tables]

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor
        self.commits = 0
        self.closed = False

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def _mock_connections(monkeypatch, *connections):
    remaining = iter(connections)
    monkeypatch.setattr(
        setup_repo.mysql.connector,
        "connect",
        lambda **_config: next(remaining),
    )


def _assert_image_rows(cursor, call_index, table_name, expected_filenames):
    query, rows = cursor.executemany_calls[call_index]
    assert f"INSERT INTO {table_name}" in query
    assert {row[1] for row in rows} == set(expected_filenames)
    assert all(row[2] == "image/png" and row[3] for row in rows)


def test_setup_skips_when_database_and_tables_exist(monkeypatch):
    required_tables = set(setup_repo.TABLE_DEFINITIONS)
    server_connection = FakeConnection(FakeCursor(database_exists=True))
    database_cursor = FakeCursor(
        tables=required_tables,
        indexes={"uq_customer_info_record"},
    )
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is False
    assert database_cursor.executed == [
        ("SHOW TABLES", None),
        ("SHOW INDEX FROM customer_info", None),
    ]
    assert not database_cursor.executemany_calls
    assert server_connection.closed
    assert database_connection.closed


def test_setup_creates_missing_tables_on_existing_database(monkeypatch):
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
        for column in ("id", "first_name", "last_name", "email_id", "phone_number")
    )
    assert "id INT AUTO_INCREMENT PRIMARY KEY" in customer_info_definition
    assert "UNIQUE KEY uq_customer_info_record" in customer_info_definition
    assert len(database_cursor.executemany_calls) == 7
    assert "users" in database_cursor.executemany_calls[0][0]
    customer_info_insert, customer_info_rows = database_cursor.executemany_calls[1]
    assert "INSERT INTO customer_info" in customer_info_insert
    assert customer_info_rows == setup_repo.CUSTOMER_INFO
    assert "carts" in database_cursor.executemany_calls[2][0]
    assert "cart_items" in database_cursor.executemany_calls[3][0]
    assert "orders" in database_cursor.executemany_calls[4][0]
    _assert_image_rows(
        database_cursor,
        5,
        "car_images",
        {
            "panther-gls-130.png",
            "rockrover-rl.png",
            "falcon-x.png",
            "quid-z-300.png",
            "rlv-minora.png",
            "fenty-500.png",
        },
    )
    _assert_image_rows(
        database_cursor,
        6,
        "car_custom_images",
        {
            "panther-gls-130-custom.png",
            "rockrover-rl-custom.png",
            "falcon-x-custom.png",
            "custom-z-custom.png",
            "rlv-minora-custom.png",
            "fenty-500-custom.png",
        },
    )
    assert server_connection.closed
    assert database_connection.closed


def test_setup_creates_database_tables_and_seed_data_when_missing(monkeypatch):
    server_cursor = FakeCursor()
    database_cursor = FakeCursor()
    server_connection = FakeConnection(server_cursor)
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is True
    assert "CREATE DATABASE" in server_cursor.executed[1][0]
    assert len(database_cursor.executemany_calls[0][1]) == 6
    assert len(database_cursor.executemany_calls[1][1]) == 2
    assert database_cursor.executemany_calls[2][1] == setup_repo.CUSTOMER_INFO
    _assert_image_rows(
        database_cursor,
        6,
        "car_images",
        {
            "panther-gls-130.png",
            "rockrover-rl.png",
            "falcon-x.png",
            "quid-z-300.png",
            "rlv-minora.png",
            "fenty-500.png",
        },
    )
    _assert_image_rows(
        database_cursor,
        7,
        "car_custom_images",
        {
            "panther-gls-130-custom.png",
            "rockrover-rl-custom.png",
            "falcon-x-custom.png",
            "custom-z-custom.png",
            "rlv-minora-custom.png",
            "fenty-500-custom.png",
        },
    )
    assert server_connection.closed
    assert database_connection.closed
    assert database_connection.commits == 1


def test_setup_adds_customer_info_unique_index_to_existing_table(monkeypatch):
    required_tables = set(setup_repo.TABLE_DEFINITIONS)
    server_connection = FakeConnection(FakeCursor(database_exists=True))
    database_cursor = FakeCursor(tables=required_tables)
    database_connection = FakeConnection(database_cursor)
    _mock_connections(monkeypatch, server_connection, database_connection)

    assert setup_repo.setup_repository() is True
    assert ("SHOW INDEX FROM customer_info", None) in database_cursor.executed
    assert any(
        "ALTER TABLE customer_info" in query
        and "UNIQUE KEY uq_customer_info_record" in query
        for query, _params in database_cursor.executed
    )
    assert database_connection.commits == 1
