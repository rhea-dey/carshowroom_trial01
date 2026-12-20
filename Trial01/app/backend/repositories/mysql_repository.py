import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast
from uuid import uuid4
import mysql.connector
from mysql.connector import errorcode

project_root = Path(__file__).resolve().parents[3]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app.backend.repositories.config import (
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
)

class MySqlRepository:
    '''MySqlRepository reads and writes all showroom data in the MySQL
    database. It uses the connection settings from config.py to run queries.'''

    def __init__(self) -> None:
        '''Saves the database connection settings from the config file.'''
        self.config = {
            "host": DB_HOST,
            "port": DB_PORT,
            "user": DB_USER,
            "password": DB_PASSWORD,
            "database": DB_NAME,
        }

    def _connect(self):
        '''Opens and returns a new connection to the database.'''
        return mysql.connector.connect(**self.config)

    def access_logindata(self, username: str) -> tuple[str, str] | None:
        '''Returns a user's name and password hash, or None if not found.'''
        connection = self._connect()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT name, password FROM users WHERE username = %s",
                (username,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            name, stored_password = row
            return str(name), str(stored_password)
        finally:
            cursor.close()
            connection.close()

    def add_customer_info(
        self,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
        '''Saves a new customer, or returns the existing one and True.'''
        connection = self._connect()
        cursor = connection.cursor()
        values = (first_name, last_name, email_id, phone_number)
        try:
            existing_record = self._find_customer_info(cursor, values)
            if existing_record is not None:
                return existing_record, True

            try:
                cursor.execute(
                    """
                    INSERT INTO customer_info
                        (first_name, last_name, email_id, phone_number)
                    VALUES (%s, %s, %s, %s)
                    """,
                    values,
                )
                connection.commit()
            except mysql.connector.IntegrityError as error:
                if error.errno != errorcode.ER_DUP_ENTRY:
                    raise
                connection.rollback()
                existing_record = self._find_customer_info(cursor, values)
                if existing_record is None:
                    raise
                return existing_record, True

            customer_info_id = cursor.lastrowid
            if customer_info_id is None:
                raise RuntimeError("Customer info was saved without an ID.")
            return {
                "id": int(customer_info_id),
                "first_name": first_name,
                "last_name": last_name,
                "email_id": email_id,
                "phone_number": phone_number,
            }, False
        finally:
            cursor.close()
            connection.close()

    def update_customer_info(
        self,
        customer_info_id: int,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
        '''Updates a customer, or returns the clashing one and True.'''
        connection = self._connect()
        cursor = connection.cursor()
        values = (first_name, last_name, email_id, phone_number)
        try:
            cursor.execute(
                """
                SELECT id, first_name, last_name, email_id, phone_number
                FROM customer_info
                WHERE id = %s
                """,
                (customer_info_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise LookupError("Customer record no longer exists.")
            _, current_first, current_last, current_email, current_phone = row
            current_record = {
                "id": customer_info_id,
                "first_name": current_first,
                "last_name": current_last,
                "email_id": current_email,
                "phone_number": current_phone,
            }
            current_values = (
                current_record["first_name"],
                current_record["last_name"],
                current_record["email_id"],
                current_record["phone_number"],
            )
            if current_values == values:
                return current_record, False

            existing_record = self._find_customer_info(cursor, values)
            if (
                existing_record is not None
                and existing_record["id"] != customer_info_id
            ):
                return existing_record, True

            try:
                cursor.execute(
                    """
                    UPDATE customer_info
                    SET first_name = %s,
                        last_name = %s,
                        email_id = %s,
                        phone_number = %s
                    WHERE id = %s
                    """,
                    (*values, customer_info_id),
                )
                connection.commit()
            except mysql.connector.IntegrityError as error:
                if error.errno != errorcode.ER_DUP_ENTRY:
                    raise
                connection.rollback()
                existing_record = self._find_customer_info(cursor, values)
                if (
                    existing_record is None
                    or existing_record["id"] == customer_info_id
                ):
                    raise
                return existing_record, True

            return {
                "id": customer_info_id,
                "first_name": first_name,
                "last_name": last_name,
                "email_id": email_id,
                "phone_number": phone_number,
            }, False
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def _find_customer_info(
        cursor,
        values: tuple[str, str, str, str],
    ) -> dict[str, str | int] | None:
        '''Returns the saved customer matching all four details, or None.'''
        cursor.execute(
            """
            SELECT id, first_name, last_name, email_id, phone_number
            FROM customer_info
            WHERE first_name = %s
              AND last_name = %s
              AND email_id = %s
              AND phone_number = %s
            LIMIT 1
            """,
            values,
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            "id": int(row[0]),
            "first_name": row[1],
            "last_name": row[2],
            "email_id": row[3],
            "phone_number": row[4],
        }

    def get_catalog(self) -> list[dict[str, Any]]:
        '''Returns every car with its price and first image for the catalog.'''
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT car_id, model, price, category
                FROM cars
                ORDER BY cars.id
                """
            )
            rows = cast(list[dict[str, Any]], cursor.fetchall())
            cursor.execute("SELECT car_id, image_data FROM car_images")
            image_rows = cast(list[dict[str, Any]], cursor.fetchall())
            images = {row["car_id"]: row["image_data"] for row in image_rows}
        finally:
            cursor.close()
            connection.close()

        catalog: dict[str, dict[str, Any]] = {}
        for row in rows:
            car = catalog.setdefault(
                row["car_id"],
                {
                    "carId": row["car_id"],
                    "model": row["model"],
                    "price": row["price"],
                    "displayPrice": self._format_price(row["price"]),
                    "category": row["category"],
                    "images": (
                        [images[row["car_id"]]]
                        if row["car_id"] in images
                        else []
                    ),
                },
            )
        return list(catalog.values())

    def add_booking(
        self,
        customer_id: str,
        car_id: str,
        customizations: dict[str, str] | None = None,
    ) -> str:
        '''Saves a pending booking and returns its ID, or raises if no car.'''
        connection = self._connect()
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT 1 FROM cars WHERE car_id = %s", (car_id,))
            if cursor.fetchone() is None:
                raise ValueError("Car not found")

            booking_token = uuid4().hex[:12].upper()
            booking_id = (
                f"{booking_token[:4]}-{booking_token[4:8]}-{booking_token[8:]}"
            )
            confirmation_date = (
                datetime.now(timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z")
            )
            cursor.execute(
                """
                INSERT INTO orders
                    (
                        booking_id,
                        customer_id,
                        car_id,
                        status,
                        confirmation_date,
                        customizations
                    )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    booking_id,
                    customer_id,
                    car_id,
                    "pending",
                    confirmation_date,
                    json.dumps(customizations or {}),
                ),
            )
            connection.commit()
            return booking_id
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def _format_price(price: Any) -> str:
        '''Turns a price into rupees with Indian commas, e.g. ₹12,50,000.'''
        if price is None:
            return "Price unavailable"
        numeric_price = float(price)
        text = str(int(numeric_price))
        if len(text) <= 3:
            return f"₹{text}"
        last_three = text[-3:]
        remaining = text[:-3]
        groups: list[str] = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        return f"₹{','.join(groups + [last_three])}"

    def get_car_detail(self, car_id: str) -> dict[str, Any] | None:
        '''Returns the details and images of one car, or None if missing.'''
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT car_id, model, price, category, engine, description,
                       fuel_capacity, dimensions, features, mileage,
                       highest_speed
                FROM cars
                WHERE car_id = %s
                """,
                (car_id,),
            )
            row = cast(dict[str, Any] | None, cursor.fetchone())
            if row is None:
                return None

            cursor.execute(
                "SELECT image_data FROM car_images WHERE car_id = %s",
                (car_id,),
            )
            image_rows = cast(list[dict[str, Any]], cursor.fetchall())
            cursor.execute(
                "SELECT image_data FROM car_custom_images WHERE car_id = %s",
                (car_id,),
            )
            custom_image_rows = cast(list[dict[str, Any]], cursor.fetchall())
        finally:
            cursor.close()
            connection.close()

        features = row["features"].split("; ")
        return {
            "carId": row["car_id"],
            "model": row["model"],
            "price": row["price"],
            "displayPrice": self._format_price(row["price"]),
            "category": row["category"],
            "description": row["description"],
            "fuelCapacity": row["fuel_capacity"],
            "dimensions": row["dimensions"],
            "features": features,
            "engine": row["engine"],
            "mileage": row["mileage"],
            "highestSpeed": row["highest_speed"],
            "images": [image["image_data"] for image in image_rows],
            "customImages": [
                image["image_data"] for image in custom_image_rows
            ],
        }