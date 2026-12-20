# RheaLasya Car Showroom - Product Requirements and Status

**Document status:** Current implementation specification

**Application:** RheaLasya Car Showroom

**Platform:** Windows desktop application

**Technology:** Python, Tkinter, Pillow, MySQL, ReportLab

## 1. Product Summary

RheaLasya Car Showroom is a desktop sales-assistance application that allows a logged-in sales representative to browse a vehicle catalog, review detailed specifications, personalize selected vehicles, compare up to three models, capture customer information, create a booking, and generate a PDF invoice.

The application is a local two-tier desktop system:

- the Tkinter frontend provides the user interface;
- Python backend services coordinate authentication, catalog access, customer information, and booking operations;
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

- both fields are required, and a warning is shown if either is empty;
- authentication is performed by the backend service;
- the repository reads the matching user record from MySQL;
- passwords are verified by hashing the typed password with the stored salt (PBKDF2-SHA256) and comparing it with the stored hash;
- a missing user and a wrong password produce the same login failure;
- invalid credentials display the message "Invalid username or password.";
- successful authentication opens the main showroom window, which shows its header (with Customer Info and Help buttons) and background for about three seconds before the catalog appears.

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

- one primary image;
- vehicle model;
- display price;
- category;
- a checkbox for adding the vehicle to, or removing it from, the comparison shortlist.

Implemented behavior:

- cards are shown in a scrollable grid of three columns, ordered by database ID;
- selecting a card or its image opens the vehicle details page;
- a vehicle added from the catalog uses its default exterior colour, Black interior, and 16 Inch wheels;
- once at least one vehicle is shortlisted, a bar shows its thumbnails and a "Compare Selection (n/3)" button that opens the comparison page;
- search filters the in-memory catalog while typing and when the Search button is selected;
- search text is matched against all catalog fields of a vehicle (car ID, model, price, display price, and category);
- the shortlist supports a maximum of three vehicles;
- duplicate vehicles cannot be added to the shortlist.

### 4.3 Vehicle Details

The vehicle details page loads the complete record for the selected car ID.

The page shows:

- model and category;
- formatted price;
- description;
- engine (shown as powertrain);
- mileage (shown as efficiency);
- highest speed (shown as top speed);
- dimensions;
- features (shown as highlights);
- standard and customization preview images.

Fuel capacity is stored in the database and returned by the backend, but it is not displayed on any screen.

The details page allows customization of:

| Option | Available values |
| --- | --- |
| Exterior | Six vehicle-specific colours defined in `app/frontend/assets/catalog_assets.py` |
| Interior/seat | Black, White, Tan |
| Wheels | 16 Inch, 17 Inch |

The page offers three actions: Reserve This Vehicle, Add to Comparison, and Back to Collection.

The selected configuration is carried into comparison and booking flows.

### 4.4 Comparison

The comparison page displays up to three shortlisted vehicles side by side.

Comparison content includes, for each vehicle:

- selected vehicle image;
- model;
- price;
- exterior, interior, and wheel selections;
- dimensions;
- features (shown as highlights);
- engine (shown as powertrain);
- mileage (shown as efficiency);
- highest speed (shown as top speed);
- category.

Implemented behavior:

- each vehicle has Reserve Vehicle and Remove actions;
- an empty comparison shows a message asking the representative to add vehicles from the collection;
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
- the email address must have the form `name@domain.extension`;
- the phone number must be exactly 10 digits, and only digits can be typed;
- the OK button stays disabled until all fields are filled and valid;
- leaving an invalid email or phone field shows a warning, and the field is cleared when it is selected again;
- the dialog is opened from the Customer Info button in the header or automatically when a vehicle is reserved and no customer is active;
- after saving, the header button shows the active customer's first name;
- data can be added once and reused for later bookings in the same session;
- existing matching customer records are reused, with a message saying so;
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

Selecting Reserve This Vehicle (details page) or Reserve Vehicle (comparison page):

1. opens the customer information dialog when no customer is active;
2. creates an order after customer information is saved;
3. generates a booking reference made of 12 uppercase hexadecimal characters, formatted `XXXX-XXXX-XXXX`;
4. stores the confirmation date in UTC ISO-8601 format;
5. stores the exterior, interior, and wheel configuration as JSON;
6. stores the customer record ID (as text) as the order's customer ID;
7. displays the booking summary page.

The booking state is currently represented as `pending` and is visible through the persisted order record.

The displayed booking summary includes:

- booking reference;
- vehicle image in the selected exterior colour;
- vehicle model, category, and price;
- powertrain, efficiency, top speed, dimensions, and highlights;
- exterior, interior, and wheel selections;
- a View Invoice button;
- navigation back to the collection, and back to the comparison when more than one vehicle is shortlisted;
- a note that the booking request is recorded and payment processing is not configured in this demo.

Customer details are not shown on the summary page; they appear on the invoice.

Payment collection and live inventory allocation are not implemented.

### 4.7 Invoice

The booking summary provides a View Invoice action, which opens an invoice window.

The invoice window shows:

- RheaLasya/RheaLaysa branding as implemented by the frontend;
- booking ID;
- customer name and ID, email, and phone;
- vehicle model and car ID;
- a billing breakdown with the base vehicle price, exterior, interior, and wheel selections, customisation charges shown as included, and taxes shown as not configured;
- the final total, equal to the base vehicle price;
- a note that customisation is included and tax calculation is not configured.

If the vehicle price is missing or invalid, an error message is shown instead of the invoice.

The invoice window provides three actions:

- Email Invoice: opens the default email application with a draft, addressed to the customer's email address, containing the invoice text (nothing is sent automatically);
- Print Invoice: generates the PDF in the system temporary folder and sends it to the operating system print handler;
- Download Invoice: saves the invoice as a PDF at a location chosen by the representative.

PDF output is generated with ReportLab and contains the booking and customer details, the billing breakdown, and the final total. The application does not calculate taxes or additional customisation charges.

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

The services are invoked directly from the Tkinter frontend through a shared `backendservice` instance (created from `CarShowroomBackend` when the module is imported). There is no HTTP routing layer in the current implementation.

### 5.3 Authentication Service

`AuthService` in `app/backend/services/auth_service.py`:

- loads user credentials through the repository;
- verifies the supplied password with its `_verify_password` method;
- returns `{"success": True}` for valid credentials;
- raises `ValueError("Login Failure")` for invalid credentials.

Password hashing is provided by two helpers in the same file: `hash_password` (used by the database setup script and tests) creates a salted hash, and `_hash_with_salt` applies PBKDF2-SHA256 to a password and a salt.

Passwords are stored with the format:

```text
<salt>$<hash>
```

The salt is 32 random hexadecimal characters (16 random bytes) generated for every password. The hash is the hexadecimal PBKDF2-SHA256 result of the password and salt using 100,000 iterations. Databases created with the earlier `pbkdf2_sha256$<iterations>$<salt-hex>$<hash-hex>` format must be re-seeded, because those hashes are no longer accepted.

### 5.4 Catalog, Customer Information, and Booking Services

`CatalogService` delegates catalog and vehicle detail reads to the MySQL repository and raises `ValueError` when a requested car does not exist.

`CustomerInfoService` delegates adding and updating customer records to the MySQL repository.

`BookingService`:

- verifies that the car exists and raises `ValueError("Car not found")` otherwise;
- delegates order creation to the MySQL repository;
- returns the generated booking ID.

## 6. Database Design

The application uses a database named `car_showroom` by default. The name can be overridden with `CARSHOWROOM_DB_NAME`.

### 6.1 `users`

Stores sales-representative login credentials.

| Column | Description |
| --- | --- |
| `username` | Primary key and login name |
| `password` | Salted PBKDF2-SHA256 hash stored as `<salt>$<hash>` |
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
| `customer_id` | `customer_info.id` stored as text (no foreign key) |
| `car_id` | Foreign key to `cars.car_id` |
| `status` | Current order status (`pending` for new bookings and for the seeded example order) |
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
- login failures show one generic message, so they do not reveal whether the username or the password was wrong;
- the application does not store invoice content in the database; a PDF is written only when the representative downloads or prints an invoice (printing leaves a temporary PDF in the system temporary folder).

### 11.4 Maintainability

- frontend, backend, repositories, and setup code are separated;
- shared theming and catalog asset helpers centralize UI behavior;
- type hints are used on service and repository methods to make operations explicit;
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
- automatic email delivery for invoices (the application only opens a draft in the default email application);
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
11. an invoice can be viewed, downloaded as a PDF, printed, or drafted by email;
12. the test suite passes in the configured environment.