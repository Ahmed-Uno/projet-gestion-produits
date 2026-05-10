# FreshHub - Gestion des Produits Alimentaires

FreshHub is now simplified as a clean Django web application with a responsive Bootstrap interface, working CRUD flows, one main warehouse, FIFO lot consumption, supplier management, alerts, and PDF/Excel reporting.

## What changed

- simpler local setup with Django and SQLite by default
- one and only one warehouse in the application
- product price management with stock value display
- lighter pages with direct CRUD actions
- Docker removed from the project

## Main modules

- `apps/accounts`: authentication, roles, admin user management
- `apps/inventory`: categories, products, lots, single warehouse, FIFO
- `apps/suppliers`: suppliers and supplier orders
- `apps/operations`: notifications, reports, scheduled tasks
- `templates` and `static`: Bootstrap interface and Fetch-based interactions

## Simplified business rules

### Single warehouse

FreshHub works with one warehouse only in this version:

- the main warehouse is created automatically if missing
- new lots are automatically attached to it
- supplier orders are automatically attached to it
- the UI no longer asks the user to choose a warehouse

### Product price

Each product now has:

- `unit_price`
- computed stock value in the UI
- estimated total value in supplier orders

### FIFO

Stock consumption is still strict FIFO:

- oldest lot first
- ordered by `entry_date ASC`, then `expiration_date ASC`, then `id ASC`

## Main pages

- `/login/`: login
- `/`: dashboard
- `/products/`: products and lots CRUD
- `/suppliers/`: suppliers and orders CRUD
- `/reports/`: report generation and deletion
- `/users/`: admin user CRUD

## Quick local setup

### 1. Create the environment file

```powershell
Copy-Item .env.example .env
```

Default setup uses SQLite, so no MySQL configuration is required to start quickly.

### 2. Create a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Apply migrations

```powershell
python manage.py migrate
```

### 4. Load demo data

```powershell
python manage.py seed_freshhub
```

Demo accounts:

- Admin: `admin / Admin@12345`
- Collaborator: `collab / Collab@12345`

### 5. Run the application

```powershell
python manage.py runserver
```

Open:

- `http://127.0.0.1:8000`

## Optional services

Celery and Redis are still supported for automated alerts and scheduled reporting, but they are optional for a first local run.

Supplier order emails now open in your default mail client by default:

- `ORDER_EMAIL_DELIVERY_MODE=mailto`
- when a supplier order is created, FreshHub prepares the email and opens a draft in your mail client
- the order remains stored in FreshHub, and an in-app notification is also created

If you want to switch supplier order emails back to direct SMTP sending later:

- set `ORDER_EMAIL_DELIVERY_MODE=sync`
- keep the SMTP variables in `.env`

If you want to switch supplier order emails to Celery later:

- set `ORDER_EMAIL_DELIVERY_MODE=async`
- start the Celery worker before creating supplier orders

If you want the async features later:

```powershell
celery -A freshhub worker -l info
```

```powershell
celery -A freshhub beat -l info
```

## CRUD coverage

The simplified UI includes direct CRUD actions for the main entities:

- products: create, read, update, delete
- lots: create, read, update, delete
- suppliers: create, read, update, delete
- orders: create, read, update, delete
- users: create, read, update, delete
- reports: create, read, delete

## Reports

Reports are generated in:

- PDF with ReportLab
- Excel with openpyxl

Files are stored under:

- `media/reports/`

## Tests

Included tests cover:

- FIFO logic
- protected API access
- password hashing
- alert cooldown behavior

Run:

```powershell
python manage.py test
```

## Notes

- If you want to switch back to MySQL later, change `DB_ENGINE` in `.env`.
- If you switch to MySQL later, install the adapter separately with `pip install mysqlclient`.
- For the simplest demo mode, keep SQLite and the console email backend.
- For real supplier emails, replace the console email backend in `.env` with your SMTP configuration.
