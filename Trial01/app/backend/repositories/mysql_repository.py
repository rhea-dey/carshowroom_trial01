import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import mysql.connector
from mysql.connector import errorcode

project_root = Path(__file__).resolve().parents[3]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app.backend.repositories.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER
from app.backend.repositories.setup_repo.setup_repo import setup_repository

class MySqlRepository:
    """MySQL-backed repository for showroom data."""

    def __init__(self) -> None:
        self.config = {
            "host": DB_HOST,
            "port": DB_PORT,
            "user": DB_USER,
            "password": DB_PASSWORD,
            "database": DB_NAME,
        }
        setup_repository()

    def _connect(self):
        return mysql.connector.connect(**self.config)

    def validate_login(self, username: str, password: str) -> str | None:
        connection = self._connect()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT name FROM users WHERE username = %s AND password = %s",
                (username, password),
            )
            row = cursor.fetchone()
            return row[0] if row else None
        finally:
            cursor.close()
            connection.close()

    def add_customer_info(self, first_name: str, last_name: str, email_id: str, phone_number: str) -> tuple[dict[str, str | int], bool]:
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

    def update_customer_info(self, customer_info_id: int, first_name: str, last_name: str, email_id: str, phone_number: str) -> tuple[dict[str, str | int], bool]:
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
            current_record = {
                "id": int(row[0]),
                "first_name": row[1],
                "last_name": row[2],
                "email_id": row[3],
                "phone_number": row[4],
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
                if existing_record is None or existing_record["id"] == customer_info_id:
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
    def _find_customer_info(cursor, values: tuple[str, str, str, str]) -> dict[str, str | int] | None:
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
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT car_id, model, price, category, color
                FROM cars
                ORDER BY cars.id
                """
            )
            rows = cursor.fetchall()
            cursor.execute("SELECT car_id, image_data FROM car_images")
            images = {row["car_id"]: row["image_data"] for row in cursor.fetchall()}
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
                    "specs": {"color": row["color"]},
                    "images": [images[row["car_id"]]] if row["car_id"] in images else [],
                },
            )
        return list(catalog.values())

    def add_cart_item(self, customer_id: str, pi_info: dict[str, Any]) -> str:
        car_id = str(pi_info["carId"])
        connection = self._connect()
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT price FROM cars WHERE car_id = %s", (car_id,))
            car = cursor.fetchone()
            if car is None:
                raise ValueError("Car not found")

            cart_id = f"cart-{uuid4().hex}"
            cursor.execute(
                "INSERT INTO carts (cart_id, customer_id) VALUES (%s, %s)",
                (cart_id, customer_id),
            )
            cursor.execute(
                """
                INSERT INTO cart_items
                    (cart_id, car_id, customizations, price)
                VALUES (%s, %s, %s, %s)
                """,
                (cart_id, car_id, json.dumps(pi_info["customizations"]), car[0]),
            )
            connection.commit()
            return cart_id
        finally:
            cursor.close()
            connection.close()

    def get_cart(self, cart_id: str) -> dict[str, Any] | None:
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT cart_id, customer_id FROM carts WHERE cart_id = %s",
                (cart_id,),
            )
            cart = cursor.fetchone()
            if cart is None:
                return None

            cursor.execute(
                """
                SELECT car_id, customizations, price
                FROM cart_items
                WHERE cart_id = %s
                ORDER BY id
                """,
                (cart_id,),
            )
            items = [
                {
                    "carId": row["car_id"],
                    "customizations": json.loads(row["customizations"]),
                    "price": float(row["price"]),
                }
                for row in cursor.fetchall()
            ]
            return {
                "cartId": cart["cart_id"],
                "customerId": cart["customer_id"],
                "items": items,
            }
        finally:
            cursor.close()
            connection.close()

    def add_booking(
        self,
        customer_id: str,
        car_id: str,
        customizations: dict[str, str] | None = None,
    ) -> str:
        connection = self._connect()
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT 1 FROM cars WHERE car_id = %s", (car_id,))
            if cursor.fetchone() is None:
                raise ValueError("Car not found")

            booking_id = f"booking-{uuid4().hex}"
            confirmation_date = (
                datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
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

    def get_order(self, booking_id: str) -> dict[str, Any] | None:
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT
                    booking_id,
                    customer_id,
                    car_id,
                    status,
                    confirmation_date,
                    customizations
                FROM orders
                WHERE booking_id = %s
                """,
                (booking_id,),
            )
            order = cursor.fetchone()
            if order is None:
                return None
            return {
                "bookingId": order["booking_id"],
                "carId": order["car_id"],
                "customerId": order["customer_id"],
                "status": order["status"],
                "confirmationDate": order["confirmation_date"],
                "customizations": (
                    json.loads(order["customizations"])
                    if order["customizations"]
                    else {}
                ),
            }
        finally:
            cursor.close()
            connection.close()

    @staticmethod
    def _format_price(price: Any) -> str:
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
        connection = self._connect()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT car_id, model, price, category, engine, color,
                       fuel_capacity, dimensions, features, mileage, highest_speed
                FROM cars
                WHERE car_id = %s
                """,
                (car_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None

            cursor.execute(
                "SELECT image_data FROM car_images WHERE car_id = %s",
                (car_id,),
            )
            image_rows = cursor.fetchall()
            cursor.execute(
                "SELECT image_data FROM car_custom_images WHERE car_id = %s",
                (car_id,),
            )
            custom_image_rows = cursor.fetchall()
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
            "specs": {"engine": row["engine"], "color": row["color"]},
            "dimensions": row["dimensions"],
            "features": features,
            "mileage": row["mileage"],
            "highestSpeed": row["highest_speed"],
            "details": {
                "category": row["category"],
                "fuelCapacity": row["fuel_capacity"],
                "dimensions": row["dimensions"],
                "features": features,
                "engine": row["engine"],
                "mileage": row["mileage"],
                "highestSpeed": row["highest_speed"],
            },
            "images": [image["image_data"] for image in image_rows],
            "customImages": [image["image_data"] for image in custom_image_rows],
        }