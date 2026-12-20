import json
import mimetypes
import sys
from pathlib import Path
from typing import cast
import mysql.connector

project_root = Path(__file__).resolve().parents[4]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app.backend.repositories.config import (
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
)
from app.backend.services.auth_service import hash_password

TABLE_DEFINITIONS = {
    "cars": """
        CREATE TABLE cars (
            id INT AUTO_INCREMENT PRIMARY KEY,
            car_id VARCHAR(20) NOT NULL UNIQUE,
            model VARCHAR(100) NOT NULL,
            price DECIMAL(10, 2) NOT NULL DEFAULT 0,
            engine TEXT NOT NULL,
            description VARCHAR(255) NOT NULL DEFAULT '',
            category VARCHAR(100) NOT NULL,
            fuel_capacity VARCHAR(50) NOT NULL,
            dimensions TEXT NOT NULL,
            features TEXT NOT NULL,
            mileage VARCHAR(50) NOT NULL,
            highest_speed VARCHAR(50) NOT NULL
        )
    """,
    "users": """
        CREATE TABLE users (
            username VARCHAR(100) PRIMARY KEY,
            password VARCHAR(255) NOT NULL,
            name VARCHAR(255) NOT NULL
        )
    """,
    "customer_info": """
        CREATE TABLE customer_info (
            id INT AUTO_INCREMENT PRIMARY KEY,
            first_name VARCHAR(100) NOT NULL,
            last_name VARCHAR(100) NOT NULL,
            email_id VARCHAR(255) NOT NULL,
            phone_number VARCHAR(20) NOT NULL,
            UNIQUE KEY uq_customer_info_record
                (first_name, last_name, email_id, phone_number)
        )
    """,
    "orders": """
        CREATE TABLE orders (
            booking_id VARCHAR(100) PRIMARY KEY,
            customer_id VARCHAR(100) NOT NULL,
            car_id VARCHAR(20) NOT NULL,
            status VARCHAR(50) NOT NULL,
            confirmation_date VARCHAR(40) NOT NULL,
            customizations TEXT NOT NULL,
            FOREIGN KEY (car_id) REFERENCES cars (car_id)
        )
    """,
    "car_images": """
        CREATE TABLE car_images (
            image_id BIGINT AUTO_INCREMENT PRIMARY KEY,
            car_id VARCHAR(20) NOT NULL,
            filename VARCHAR(255) NOT NULL,
            mime_type VARCHAR(100) NOT NULL,
            image_data LONGBLOB NOT NULL,
            UNIQUE KEY uq_car_image (car_id, filename),
            FOREIGN KEY (car_id) REFERENCES cars (car_id) ON DELETE CASCADE
        )
    """,
    "car_custom_images": """
        CREATE TABLE car_custom_images (
            image_id BIGINT AUTO_INCREMENT PRIMARY KEY,
            car_id VARCHAR(20) NOT NULL,
            filename VARCHAR(255) NOT NULL,
            mime_type VARCHAR(100) NOT NULL,
            image_data LONGBLOB NOT NULL,
            UNIQUE KEY uq_car_custom_image (car_id, filename),
            FOREIGN KEY (car_id) REFERENCES cars (car_id) ON DELETE CASCADE
        )
    """,
}

CARS = [
    (
        "CR-101", "Panther GLS 130", 12500000,
        "Twin-Turbo V6; 6 Cylinders; Petrol; 350-500 hp",
        (
            "Twin-turbo punch meets heated-seat comfort: the Panther GLS 130 "
            "brings a bold 300 km/h presence and a cockpit made for the long "
            "way home."
        ),
        "Sedan Sports Car", "50L-57L",
        (
            "Length: 4,300-4,600 mm; Width: 1,800-1,900 mm; "
            "Height: 1,200-1,300 mm"
        ),
        (
            "Digital Screen; Charging port; Ambient Lighting; Reclinalbe "
            "Seats; Ample Trunk Space; Seat Warmers"
        ),
        "7-9 km/l", "300 km/hr",
    ),
    (
        "CR-102", "RockRover RL", 24000000,
        "3.0L twin turbo V6 petrol engine; 7-speed automatic transmission; RWD",
        (
            "Rear-wheel-drive swagger, twin-turbo thrust, and a 310 km/h top "
            "speed give the RockRover RL a seriously fast lane all its own."
        ),
        "Sedan Sports Car", "45L-50L",
        (
            "Length: 4,500-4,600 mm; Width: 1,800-1,890 mm; "
            "Height: 1,200-1,250 mm"
        ),
        (
            "Digital Screen; Charging port; Ambient Lighting; Reclinalbe "
            "Seats; Aerodynamic body kit; ABS (anti-lock braking system)"
        ),
        "11-13 km/l", "310 km/hr",
    ),
    (
        "CR-103", "Falcon X", 8500000,
        "2.5L Twin-Turbo V6; 6 Cylinders; Diesel; 320-420 hp",
        (
            "Family-sized space takes flight with twin-turbo diesel muscle, "
            "a panoramic sunroof, and room to bring the whole crew along for "
            "the ride."
        ),
        "Family SUV Car", "65L-67L",
        (
            "Length: 4,600-4,800 mm; Width: 1,900-1,950 mm; "
            "Height: 1,700-1,780 mm"
        ),
        (
            "Digital Screen; Charging port; Ambient Lighting; Reclinalbe "
            "Seats; Ample Trunk Space; Panoramic sunroof"
        ),
        "13-14 km/l", "260 km/hr",
    ),
    (
        "CR-104", "Quid Z-300", 4200000,
        "2.0L turbo inline-4; 4 Cylinders; Petrol; 220-310 hp",
        (
            "Turbocharged pep, clever everyday comforts, and 15-16 km/l "
            "mileage make the Quid Z-300 a smooth rhythm for every family "
            "outing."
        ),
        "Family Sedan Car", "56L-60L",
        (
            "Length: 4,600-4,700 mm; Width: 1,800-1,810 mm; "
            "Height: 1,400-1,455 mm"
        ),
        (
            "Digital Screen; Keyless entry; Dual-zone AC; Reclinalbe Seats; "
            "Ample Trunk Space; Rear parking sensors"
        ),
        "15-16 km/l", "240 km/hr",
    ),
    (
        "CR-105", "RLV Minora", 18000000,
        "Supercharged V8; 8 cylinders; Petrol; 600-800 hp",
        (
            "A supercharged V8 soundtrack, up to 800 hp, and 305 km/h "
            "capability put the RLV Minora in a class of its own: a grand "
            "tourer with full-throttle showstopper energy."
        ),
        "Sedan Sports Car", "70L-73L",
        (
            "Length: 4,300-4,600 mm; Width: 1,800-1,900 mm; "
            "Height: 1,200-1,300 mm"
        ),
        (
            "Digital Screen; Keyless entry; Dual-zone AC; Reclinalbe Seats; "
            "Ambient Lighting; Rear parking sensors"
        ),
        "8-10 km/l", "305 km/hr",
    ),
    (
        "CR-106", "Fenty 500", 9500000,
        "Hybrid Powertrain; V6 + Electric Motor; Petrol + Electric; 400-600 hp",
        (
            "V6 power joins electric assist for a punchy hybrid family "
            "sedan, pairing up to 600 hp with a polished, tech-filled cabin "
            "for the daily groove."
        ),
        "Family Sedan Car", "35L-40L",
        (
            "Length: 4,600-4,700 mm; Width: 1,800-1,810 mm; "
            "Height: 1,400-1,455 mm"
        ),
        (
            "Digital Screen; Charging Port; Dual-Zone AC; Ambient Lighting; "
            "Keyless Entry; Ample Trunk Space"
        ),
        "8-10 km/l", "200 km/hr",
    ),
]

USERS = [
    ("salesrep1", "password123", "Rhea Dey"),
    ("salesrep2", "password456", "Lasya G"),
]

CUSTOMER_INFO = [
    ("Alex", "Morgan", "alex.morgan@example.com", "2025550101"),
]

# Matches what the app saves for a new booking: an XXXX-XXXX-XXXX reference,
# the customer_info id (as text), a "pending" status, a UTC timestamp, and
# the exterior/interior/wheel choices stored as JSON.
ORDERS = [
    (
        "7F3A-9C21-B84E",
        "1",
        "CR-101",
        "pending",
        "2026-08-16T10:30:00Z",
        json.dumps(
            {
                "carColour": "Purple",
                "seatColour": "Black",
                "tyreSize": "16 Inch",
            }
        ),
    ),
]

IMAGE_FILES = {
    "CR-101": "images/01.panther-gls-130.png",
    "CR-102": "images/02.rockrover-rl.png",
    "CR-103": "images/03.falcon-x.png",
    "CR-104": "images/04.quid-z-300.png",
    "CR-105": "images/05.rlv-minora.png",
    "CR-106": "images/06.fenty-500.png",
}

CUSTOM_IMAGE_FILES = {
    "CR-101": "images/customization/01.panther-gls-130-colors.png",
    "CR-102": "images/customization/02.rockrover-rl-colors.png",
    "CR-103": "images/customization/03.falcon-x-colors.png",
    "CR-104": "images/customization/04.quid-z-300-colors.png",
    "CR-105": "images/customization/05.rlv-minora-colors.png",
    "CR-106": "images/customization/06.fenty-500-colors.png",
}

def _create_missing_tables(cursor, existing_tables: set[str]) -> set[str]:
    '''Creates the tables that do not exist yet and returns their names.'''
    missing_tables = {
        table_name
        for table_name in TABLE_DEFINITIONS
        if table_name not in existing_tables
    }
    for table_name, definition in TABLE_DEFINITIONS.items():
        if table_name in missing_tables:
            cursor.execute(definition)
    return missing_tables

def _seed_cars(cursor) -> None:
    '''Adds the starting list of cars to the cars table.'''
    cursor.executemany(
        """
        INSERT INTO cars
        (car_id, model, price, engine, description, category, fuel_capacity,
         dimensions, features, mileage, highest_speed)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        CARS,
    )

def _seed_users(cursor) -> None:
    '''Adds the starting sales reps to the users table, passwords hashed.'''
    users = [
        (username, hash_password(password), name)
        for username, password, name in USERS
    ]
    cursor.executemany(
        "INSERT INTO users (username, password, name) VALUES (%s, %s, %s)",
        users,
    )

def _seed_customer_info(cursor) -> None:
    '''Adds the starting customer to the customer_info table.'''
    cursor.executemany(
        """
        INSERT INTO customer_info
            (first_name, last_name, email_id, phone_number)
        VALUES (%s, %s, %s, %s)
        """,
        CUSTOMER_INFO,
    )

def _seed_order(cursor) -> None:
    '''Adds the starting booking to the orders table if it is not there.'''
    cursor.executemany(
        """
        INSERT IGNORE INTO orders
            (
                booking_id, customer_id, car_id, status,
                confirmation_date, customizations
            )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        ORDERS,
    )

def _load_image_rows(
    image_files: dict[str, str],
) -> list[tuple[str, str, str, bytes]]:
    '''Reads each image file and returns its car ID, name, type and bytes.'''
    image_directory = Path(__file__).resolve().parent
    image_rows = []
    for car_id, relative_path in image_files.items():
        image_path = image_directory / relative_path
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        mime_type, _encoding = mimetypes.guess_type(image_path.name)
        if mime_type is None:
            raise ValueError(f"Unsupported image type: {image_path}")

        image_rows.append(
            (car_id, image_path.name, mime_type, image_path.read_bytes())
        )
    return image_rows

def _seed_images(cursor, table_name: str, image_files: dict[str, str]) -> None:
    '''Saves the car image files into the given image table.'''
    image_rows = _load_image_rows(image_files)

    cursor.executemany(
        f"""
        INSERT INTO {table_name} (car_id, filename, mime_type, image_data)
        VALUES (%s, %s, %s, %s)
        """,
        image_rows,
    )

def setup_repository() -> bool:
    '''Creates the missing database and tables, and fills new ones with data.
    Returns True if anything was created.'''
    server_config = {
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "password": DB_PASSWORD,
    }
    connection = mysql.connector.connect(**server_config)
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA "
                "WHERE SCHEMA_NAME = %s",
                (DB_NAME,),
            )
            database_created = cursor.fetchone() is None
            if database_created:
                cursor.execute(f"CREATE DATABASE `{DB_NAME}`")
                connection.commit()
        finally:
            cursor.close()
    finally:
        connection.close()

    connection = mysql.connector.connect(
        **{**server_config, "database": DB_NAME}
    )
    try:
        cursor = connection.cursor()
        try:
            cursor.execute("SHOW TABLES")
            table_rows = cast(list[tuple[str]], cursor.fetchall())
            existing_tables = {row[0] for row in table_rows}
            missing_tables = _create_missing_tables(cursor, existing_tables)

            if "cars" in missing_tables:
                _seed_cars(cursor)
            if "users" in missing_tables:
                _seed_users(cursor)
            if "customer_info" in missing_tables:
                _seed_customer_info(cursor)
            if "orders" in missing_tables:
                _seed_order(cursor)
            if "car_images" in missing_tables:
                _seed_images(cursor, "car_images", IMAGE_FILES)
            if "car_custom_images" in missing_tables:
                _seed_images(cursor, "car_custom_images", CUSTOM_IMAGE_FILES)

            connection.commit()
        finally:
            cursor.close()
    finally:
        connection.close()

    return database_created or bool(missing_tables)


if __name__ == "__main__":
    if setup_repository():
        print(f"Repository database '{DB_NAME}' initialized or updated.")
    else:
        print(f"Database '{DB_NAME}' and all repository tables already exist.")