# RheaLasya Car Showroom

RheaLasya Car Showroom is a desktop vehicle sales and booking application built with Python, Tkinter, and MySQL. It provides sales representatives with an interactive showroom experience for browsing vehicles, comparing configurations, recording customer information, creating bookings, and generating PDF invoices.

## Features

- **Sales-representative login** with PBKDF2-SHA256 password hashing
- **Vehicle catalog** with images, prices, categories, and search
- **Vehicle details** for description, engine, dimensions, mileage, top speed, and features
- **Customisation preview** for exterior colour, interior/seat colour, and tyre size
- **Side-by-side comparison** for up to three selected vehicles
- **Customer information** capture and updating
- **Booking creation** with a generated booking reference and UTC confirmation date
- **PDF invoices** containing vehicle, customer, configuration, and billing details, which can be downloaded, printed, or emailed (opens your default email application)
- **Database setup script** that creates the database, tables, sample users, vehicles, customer data, a booking, and image assets (run once before the first launch)

## Technology Stack

| Area | Technology |
| --- | --- |
| Desktop UI | Python 3.10+, Tkinter, Pillow |
| Application structure | Python backend services and repositories |
| Database | MySQL |
| Database driver | `mysql-connector-python` |
| Password security | PBKDF2-SHA256 with a unique random salt |
| PDF generation | ReportLab |
| Tests | pytest |

## Project Structure

```text
carshowroom_trial01/
|-- README.md
|-- Documentation/
|   `-- ProjectDoc.docx
`-- Trial01/
    |-- main.py
    |-- app/
    |   |-- backend/
    |   |   |-- backend_service.py
    |   |   |-- repositories/
    |   |   |   |-- mysql_repository.py
    |   |   |   |-- setup_repo/
    |   |   |   `-- ...
    |   |   `-- services/
    |   |       |-- auth_service.py
    |   |       `-- ...
    |   `-- frontend/
    |       |-- assets/
    |       |-- login_window.py
    |       |-- main_window.py
    |       `-- ...
    |-- requirements.txt
    |-- .env.example
    |-- CarShowRoom.PRD.md    
    `-- tests/
        `-- test_*.py
```

The backend is exposed through the `backendservice` object (an instance of `CarShowroomBackend`), with separate service classes for authentication, catalog access, customer information, and booking. The MySQL repository manages database reads and writes, while the Tkinter frontend contains the login, catalog, comparison, reservation, customer, and invoice screens.

## Requirements

- Windows with Python 3.10 or later
- Tkinter support in the Python installation
- MySQL Server 8.x or a compatible MySQL server
- A local or reachable MySQL account with permission to create a database and tables

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/rhea-dey/carshowroom_trial01.git
cd carshowroom_trial01
```

### 2. Install Python and create a virtual environment

Download Python for Windows from [python.org/downloads](https://www.python.org/downloads/windows/) and run the installer. Keep **tcl/tk and IDLE** selected (this provides Tkinter) and the **py launcher** option enabled. Optionally tick **Add python.exe to PATH**.

From the repository root:

```powershell
cd .\Trial01
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Download and install MySQL Server

The Python package `mysql-connector-python` lets this project connect to MySQL; it does **not** install the MySQL database server. Install and start MySQL Server separately:

1. Open the official [MySQL Community Server downloads](https://dev.mysql.com/downloads/mysql/) page and select a supported MySQL 8.x release for Microsoft Windows. Follow the [official Windows installation guide](https://dev.mysql.com/doc/refman/8.4/en/windows-installation.html).
2. Download and run the Windows installer package offered for that release. If the download page offers MySQL Installer, you can use it to install **MySQL Server**; MySQL Workbench is optional and provides a graphical database client.
3. During setup, choose a development/local computer configuration, keep TCP/IP enabled on port `3306`, and configure MySQL Server to run as a Windows service. Enable starting the service with Windows if you want the database available whenever you use the app.
4. Set a strong password for the MySQL `root` account and keep it available for the next step. Do not commit it to the repository.
5. Finish setup and confirm the MySQL service is running. You can check Windows **Services** for a service named similar to `MySQL80`, or inspect MySQL services in PowerShell:

   ```powershell
   Get-Service *MySQL*
   ```

### 4. Configure the project connection

Create the local environment file:

```powershell
Copy-Item .\.env.example .\.env
```

Then edit `Trial01\.env`:

```dotenv
CARSHOWROOM_DB_HOST=127.0.0.1
CARSHOWROOM_DB_PORT=3306
CARSHOWROOM_DB_USER=root
CARSHOWROOM_DB_PASSWORD=your_mysql_password
CARSHOWROOM_DB_NAME=car_showroom
```

Environment variables already set in Windows take precedence over values in `.env`. Keep `.env` private; it is ignored by Git.

### 5. Initialize the project database

Run the repository setup script from the `Trial01` directory:

```powershell
python -m app.backend.repositories.setup_repo.setup_repo
```

The setup script:

- creates `CARSHOWROOM_DB_NAME` if it does not exist
- creates missing application tables
- seeds six vehicles and their image assets
- seeds sample sales representatives
- seeds sample customer and order records
- skips data seeding for tables that already exist

Run this command again after a clean database reset or after pulling database schema changes. Existing tables are not migrated or replaced automatically.

## Running the Application

With the virtual environment activated:

```powershell
python main.py
```

## Demo Login

The database setup script creates two demo sales-representative accounts:

| Username | Password | Sales representative |
| --- | --- | --- |
| `salesrep1` | `password123` | Rhea Dey |
| `salesrep2` | `password456` | Lasya G |

These credentials are intended for local demonstration and testing. Replace or remove seeded accounts before using the application outside a development environment.

## Typical User Flow

1. Sign in with a seeded or locally created sales-representative account.
2. Browse the vehicle catalog.
3. Open a vehicle to review specifications and available image previews.
4. Select exterior colour, seat colour, and tyre size.
5. Add one to three vehicles to the comparison view.
6. Compare the shortlisted vehicles and select a vehicle to reserve.
7. Enter or update customer details.
8. Confirm the booking to create an order with a unique booking reference.
9. Open the invoice to view the booking, then download it as a PDF, print it, or email it.

## Database

The application uses the following core tables:

| Table | Purpose |
| --- | --- |
| `users` | Sales-representative login data |
| `cars` | Vehicle catalogue and specifications |
| `car_images` | Standard vehicle image assets stored as binary data |
| `car_custom_images` | Customisation preview image assets |
| `customer_info` | Customer contact records |
| `orders` | Booking references, customer, vehicle, status, confirmation date, and customisations |

Customer records are deduplicated by name, email, and phone number. Creating an order records the selected customisations as JSON and generates a booking reference in the `XXXX-XXXX-XXXX` format.

## Testing

Run the test suite from the `Trial01` directory:

```powershell
python -m pytest
```

Tests cover backend access, authentication and password verification, catalog and vehicle details, booking behaviour, customer information, database setup, image handling, and invoice generation. Most tests use fake database connections and do not need MySQL. The tests in `tests/test_api.py` call the real backend, so MySQL must be running and the database must be initialized (and the demo users created) before they pass.

## Troubleshooting

### MySQL connection refused

- Confirm MySQL Server is running.
- Verify `CARSHOWROOM_DB_HOST` and `CARSHOWROOM_DB_PORT`.
- Confirm the configured account can log in and create databases.
- Check that Windows Firewall or a remote MySQL configuration allows the connection.

### Tables or catalog data are missing

Run the database setup command again:

```powershell
python -m app.backend.repositories.setup_repo.setup_repo
```

The setup script creates missing tables and seeds sample data only for the tables it creates. It does not migrate or overwrite existing tables.

### Login fails

- Use the demo credentials listed above after initializing the database.
- Confirm the `users` table contains the expected account.
- Passwords are stored as salted PBKDF2-SHA256 hashes in the format `<salt>$<hash>`, not plain text.

### `py` is not recognized

Python is not installed, is not on the `PATH`, or was installed without the `py` launcher (for example, when Python was installed by a tool such as `uv`). Follow step 2 of the installation to install Python from python.org, then reopen PowerShell. If Python is installed and `python --version` works, use `python -m venv .venv` instead of `py -3 -m venv .venv`.

### Tkinter or Pillow fails to load

- Reinstall or select a Python distribution that includes Tkinter.
- Recreate the virtual environment and reinstall `requirements.txt`.
- Confirm Pillow is installed in the active environment.

### Invoice generation fails

- Confirm ReportLab is installed.
- Choose a writable local destination when saving the PDF.
- Tax calculation and payment processing are not implemented; they are identified as not configured in the generated invoice.

## Current Scope and Limitations

- Authentication is local to the desktop application and does not use advanced mechanisms.
- The application does not provide an HTTP API or web interface.
- A booking is recorded as an order in MySQL; it does not process payment or inventory.
- Invoice customisation charges are included in the displayed vehicle price.
- Tax calculation and live payment processing are not configured.

## Documentation

Additional project documentation is available in [Documentation/ProjectDoc.docx](Documentation/ProjectDoc.docx), and the original product requirements draft is in [Trial01/CarShowRoom.PRD.md](Trial01/CarShowRoom.PRD.md).