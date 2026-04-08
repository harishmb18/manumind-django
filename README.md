# ManuMind

ManuMind is a Django-based manufacturing operations dashboard for tracking plants, machines, shifts, production logs, maintenance activity, machine health, and executive risk insights.

## Tech Stack

- Python 3.12
- Django 6
- MySQL
- Server-rendered HTML templates

## Project Structure

- `manage.py`: Django entry point
- `manumind_project/`: project settings, URLs, WSGI, ASGI
- `app/models.py`: ORM models mapped to the existing MySQL schema
- `app/forms.py`: Django forms for auth and CRUD flows
- `app/views/`: Django view modules
- `app/templates/`: HTML templates
- `app/static/`: CSS and JavaScript assets
- `app/management/commands/`: project utility commands

## Setup

1. Create or activate the virtual environment.
2. Install dependencies:

```powershell
venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and fill in your MySQL credentials.
4. Run database migrations:

```powershell
venv\Scripts\python.exe manage.py migrate
```

## Run The App

```powershell
venv\Scripts\python.exe manage.py runserver
```

Open:

- App: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`

## Seed Demo Data

This command sets the provided user password, ensures admin access for that user, and inserts sample records across the app:

```powershell
venv\Scripts\python.exe manage.py seed_demo_data --email your-email@example.com --password "YourStrongPassword"
```

## Smoke Test The Website

This command performs a login and exercises the major pages and CRUD flows using Django's test client against the real configured database:

```powershell
venv\Scripts\python.exe manage.py smoke_test_site --email your-email@example.com --password "YourStrongPassword"
```

## Notes

- The project now uses Django as the full application framework.
- The existing MySQL business tables are preserved and mapped as unmanaged Django models.
- Legacy bcrypt user passwords are accepted and upgraded automatically on successful login.
