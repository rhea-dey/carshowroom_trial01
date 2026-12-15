# RheaLasya Car Showroom - Product Requirements and Status

**Document status:** Current implementation specification

**Application:** RheaLasya Car Showroom

**Platform:** Windows desktop application

**Technology:** Python, Tkinter, Pillow, MySQL, ReportLab

## 1. Product Summary

RheaLasya Car Showroom is a desktop sales-assistance application that allows a logged-in sales representative to browse a vehicle catalog, review detailed specifications, personalize selected vehicles, compare up to three models, capture customer information, create a booking, and generate a PDF invoice.

The application is a local two-tier desktop system:

- the Tkinter frontend provides the user interface;
- Python backend services coordinate authentication, catalog access, and booking operations;
- the MySQL repository persists users, vehicles, images, customer records, and orders.

The current design does not expose an HTTP API or provide a browser-based interface.

## 2. Goals

1. Provide a fast, visual vehicle browsing experience.
2. Give sales representatives enough specification information to compare vehicles.
3. Support limited vehicle personalization and visual previews.
4. Prevent duplicate customer records during a booking flow.
5. Persist a booking and selected customizations in MySQL.
6. Generate a clear PDF invoice for the customer and sales representative.
7. Keep database setup repeatable and suitable for local demonstration.

## 3. Target User

The primary user is a sales representative who uses the application while helping a customer select and reserve a vehicle.

The application is not designed for self-service public users. Customer information is entered by the representative, and no public account registration or administrator interface is implemented.

## 4. Implemented Features

### 4.1 Sales Representative Authentication

The application opens a login window where the sales representative enters a username and password.

Implemented behavior:

- both fields are required;
- authentication is performed by the backend service;
- the repository reads the matching user record from MySQL;
- passwords are verified using PBKDF2-SHA256;
- password verification uses constant-time comparison;
- invalid credentials display a login failure message;
- successful authentication opens the main showroom window.

The account response used by the desktop UI is:

```json
{
  "success": true
}
```

A sales-representative display name is stored in the database but is not required by the current login response.

### 4.2 Vehicle Catalog

The collection page loads all vehicles from MySQL.

Each catalog card displays:

- vehicle model;
- category;
- display price;
- one primary image;
- actions for viewing details and adding the vehicle to comparison.

Implemented behavior:

- catalog records are ordered by database ID;
- search filters the in-memory catalog;
- search text is matched against catalog model and other available card text;
- vehicles can be opened by selecting their card;
- the shortlist supports a maximum of three vehicles;
- duplicate vehicles cannot be added to the shortlist.

### 4.3 Vehicle Details

The vehicle details page loads the complete record for the selected car ID.

The page shows:

- model and category;
- formatted price;
- engine;
- description;
- fuel capacity;
- dimensions;
- features;
- mileage;
- highest speed;
- standard and customization preview images.

The details page allows customization of:

| Option | Available values |
| --- | --- |
| Exterior | The vehicle-specific options defined in the frontend asset configuration |
| Interior/seat | Black, White, Tan |
| Wheels | 16 Inch, 17 Inch |

The selected configuration is carried into comparison and booking flows.

### 4.4 Comparison

The comparison page displays up to three shortlisted vehicles side by side.

Comparison content includes:

- selected vehicle image;
- model;
- price;
- category;
- engine;
- fuel capacity;
- dimensions;
- features;
- mileage;
- highest speed;
- exterior, interior, and wheel selections.

Implemented behavior:

- a vehicle can be removed from the comparison;
- a vehicle can be reserved directly from the comparison page;
- a fourth unique vehicle is rejected with an in-application message;
- adding an already-selected vehicle is rejected with an in-application message.

### 4.5 Customer Information

Before a booking is created, the representative must enter or update:

- first name;
- last name;
- email address;
- phone number.

Implemented behavior:

- all four fields are required;
- data can be added once and reused for a later step;
- existing matching customer records are reused;
- an existing record can be edited;
- edits that match another customer record reuse the existing record;
- successful saving updates the active booking customer;
- database and record errors are displayed in a dialog.

Customer records are unique by the combination of:

- first name;
- last name;
- email address;
- phone number.

### 4.6 Booking

Selecting Reserve Vehicle:

1. opens the customer information dialog when no customer is active;
2. creates an order after customer information is saved;
3. generates a 12-character alphanumeric booking reference;
4. stores the confirmation date in UTC ISO-8601 format;
5. stores the exterior, interior, and wheel configuration as JSON;
6. displays the booking summary page.

The booking state is currently represented as `pending` and is visible through the persisted order record.

The displayed booking summary includes:

- booking ID;
- customer ID and name;
- customer email and phone;
- vehicle model and car ID;
- exterior, interior, and wheel selections;
- vehicle price;
- invoice action.

Payment collection and live inventory allocation are not implemented.

### 4.7 Invoice

The booking summary provides a View Invoice action.

The invoice supports:

- previewing invoice text;
- saving an invoice as a PDF;
- opening the saved PDF;
- creating a mail draft containing the booking and vehicle details.

The invoice includes:

- RheaLasya/RheaLaysa branding as implemented by the frontend;
- booking ID;
- customer ID, name, email, and phone;
- vehicle model and car ID;
- exterior, interior, and wheel selections;
- base vehicle price;
- displayed final total;
- a note that customisation is included;
- a note that tax calculation is not configured.

PDF output is generated with ReportLab. The application does not calculate taxes or additional customisation charges.

## 5. Backend Design

### 5.1 Entry Point

`main.py` creates the root Tk window and opens `LoginWindow`.

The main window is opened after successful authentication and manages page navigation and shortlist state.

### 5.2 Backend Service

`CarShowroomBackend` in `app/backend/backend_service.py` is the application service facade.

Implemented operations:

| Operation | Purpose |
| --- | --- |
| `login(username, password)` | Authenticate a sales representative |
| `add_customer_info(...)` | Create or find a customer record |
| `update_customer_info(...)` | Update a customer record |
| `fetch_catalog()` | Return the complete catalog |
| `fetch_car_detail(car_id)` | Return details for one vehicle |
| `trigger_booking(...)` | Create an order and return its booking ID |

The services are invoked directly from the Tkinter frontend. There is no HTTP routing layer in the current implementation.

### 5.3 Authentication Service

`AuthService`:

- loads user credentials through the repository;
- verifies the supplied password with `verify_password`;
- returns `{"success": True}` for valid credentials;
- raises `ValueError("Login Failure")` for invalid credentials.

Passwords are stored with the format:

```text
pbkdf2_sha256$<iterations>$<salt-hex>$<hash-hex>
```

The implementation uses 600,000 PBKDF2 iterations and a 16-byte random salt for newly seeded passwords.

### 5.4 Catalog and Booking Services

`CatalogService` delegates catalog and vehicle detail reads to the MySQL repository.

`BookingService`:

- verifies that the car exists;
- delegates order creation to the MySQL repository;
- returns the generated booking ID.

## 6. Database Design

The application uses a database named `car_showroom` by default. The name can be overridden with `CARSHOWROOM_DB_NAME`.

### 6.1 `users`

Stores sales-representative login credentials.

| Column | Description |
| --- | --- |
| `username` | Primary key and login name |
| `password` | PBKDF2-SHA256 encoded password |
| `name` | Sales representative name |

### 6.2 `cars`

Stores vehicle catalog and specification data.

| Column | Description |
| --- | --- |
| `id` | Internal auto-increment ID |
| `car_id` | Unique public vehicle ID |
| `model` | Vehicle model name |
| `price` | Vehicle price |
| `engine` | Engine description |
| `description` | Marketing description |
| `category` | Vehicle category |
| `fuel_capacity` | Fuel tank capacity |
| `dimensions` | Vehicle dimensions |
| `features` | Semicolon-separated feature list |
| `mileage` | Fuel economy text |
| `highest_speed` | Top speed text |

### 6.3 `car_images`

Stores primary vehicle images as `LONGBLOB` values.

The table has a unique constraint on car ID and filename and deletes image records when the related car is deleted.

### 6.4 `car_custom_images`

Stores customization preview images as `LONGBLOB` values.

The table has a unique constraint on car ID and filename and deletes image records when the related car is deleted.

### 6.5 `customer_info`

Stores customer contact records.

| Column | Description |
| --- | --- |
| `id` | Internal customer ID |
| `first_name` | Customer first name |
| `last_name` | Customer last name |
| `email_id` | Customer email address |
| `phone_number` | Customer phone number |

A unique key prevents duplicate records with the same four values.

### 6.6 `orders`

Stores persisted booking requests.

| Column | Description |
| --- | --- |
| `booking_id` | Primary-key booking reference |
| `customer_id` | Customer record identifier |
| `car_id` | Foreign key to `cars.car_id` |
| `status` | Current order status |
| `confirmation_date` | UTC confirmation timestamp |
| `customizations` | JSON text containing selected options |

## 7. Database Setup and Seed Data

The setup script creates missing database objects and seeds six vehicles, two sales representatives, one customer record, and an example order.

Setup behavior:

- creates the database when it is missing;
- creates each missing table;
- seeds a table only when that table was newly created;
- loads primary and customization images from the setup repository;
- creates seeded passwords as PBKDF2-SHA256 hashes;
- commits all initialization work together;
- does not migrate or modify existing table schemas.

Setup is run separately:

```powershell
python -m app.backend.repositories.setup_repo.setup_repo
```

Application startup does not currently run database setup automatically.

## 8. Configuration

The application loads `Trial01/.env` through the standard Python library.

Supported settings:

| Setting | Default |
| --- | --- |
| `CARSHOWROOM_DB_HOST` | `127.0.0.1` |
| `CARSHOWROOM_DB_PORT` | `3306` |
| `CARSHOWROOM_DB_USER` | `root` |
| `CARSHOWROOM_DB_PASSWORD` | Empty |
| `CARSHOWROOM_DB_NAME` | `car_showroom` |

Windows environment variables take precedence over matching values in `.env`.

## 9. Demo Accounts

The setup script seeds:

| Username | Password | Representative |
| --- | --- | --- |
| `salesrep1` | `password123` | Rhea Dey |
| `salesrep2` | `password456` | Sumit Dey |

These accounts are for local demonstration only and should be replaced or removed for a production deployment.

## 10. Test Coverage

The pytest suite covers:

- login success and failure;
- PBKDF2 password generation and verification;
- catalog and car-detail responses;
- booking creation;
- customer information behavior;
- setup repository behavior;
- primary and customization image access;
- invoice and customer-related UI behavior.

Tests requiring live MySQL require a running server and configured database credentials.

## 11. Non-Functional Requirements

### 11.1 Usability

- fixed-size desktop windows use a consistent visual theme;
- catalog and comparison views use scrollable content;
- destructive or invalid actions provide clear dialog messages;
- the interface supports mouse and keyboard entry;
- background and catalog assets provide a showroom-oriented presentation.

### 11.2 Reliability

- database connections are closed with `finally` blocks;
- customer inserts handle duplicate-key integrity failures;
- booking creation verifies that the requested car exists;
- setup stops and reports file or database errors rather than silently continuing.

### 11.3 Security

- new passwords are salted and hashed before database storage;
- parameterized SQL is used for repository queries;
- local environment values are kept outside version control;
- password comparison is performed without exposing timing differences;
- the application does not store invoice content outside its generated PDF.

### 11.4 Maintainability

- frontend, backend, repositories, and setup code are separated;
- shared theming and catalog asset helpers centralize UI behavior;
- typed Python dictionaries and dataless service classes make operations explicit;
- setup and repository behavior is covered by unit tests.

## 12. Current Limitations

- no HTTP or REST API;
- no JWT, OAuth, or role-based authorization;
- no web or mobile interface;
- no full registration or account-management interface;
- no cart persistence or multi-vehicle order;
- no payment processing;
- no live inventory management;
- no tax calculation;
- no order status update workflow;
- no automatic database migration;
- no internationalization;
- no formal logging framework;
- no packaging or installer for end users.

## 13. Deferred or Future Requirements

The following items are not implemented in the current design:

- migration/version management for database schemas;
- administrator and sales-representative account management;
- JWT or OAuth authentication;
- HTTPS and network/API security;
- REST or GraphQL service endpoints;
- inventory and stock-level management;
- payment gateways;
- tax and finance calculation;
- multi-item carts;
- order history and status updates;
- email delivery for invoices;
- reporting and sales analytics;
- installer and automatic application updates;
- automated UI testing;
- production secret management;
- audit and application logging.

## 14. Acceptance Criteria

The current implementation is considered complete when:

1. MySQL is available and configured.
2. the setup script initializes the database and seed data;
3. a seeded user can sign in successfully;
4. the catalog displays vehicles and images;
5. catalog search reduces the displayed vehicle set;
6. vehicle details and customizations are available;
7. no more than three unique vehicles can be compared;
8. customer information is saved or reused correctly;
9. booking creation persists an order and returns a booking ID;
10. booking customizations are stored in the order record;
11. an invoice can be previewed, saved, opened, or drafted by email;
12. the test suite passes in the configured environment.
