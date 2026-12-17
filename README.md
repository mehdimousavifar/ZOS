# Zahedan OS

Internal operational request management system for Zahedan Aluminum.

## Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Simple JWT
- drf-spectacular

## Backend Setup

### 1. Create a virtual environment

Open PowerShell from the repository root.

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
cd zos
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Create a local PostgreSQL database and configure its credentials
in `.env`. Generate independent values for SECRET_KEY and
JWT_SIGNING_KEY.

### 4. Apply migrations

```bash
python manage.py migrate
```

### 5. Create a development superuser

```bash
python manage.py createsuperuser
```

Use `manager` as the operational role for the initial development
administrator.

### 6. Run the development server

```bash
python manage.py runserver
```

## API Documentation

- Swagger UI: http://127.0.0.1:8000/api/docs/
- ReDoc: http://127.0.0.1:8000/api/redoc/
- OpenAPI Schema: http://127.0.0.1:8000/api/schema/

Documentation routes are available in development with DEBUG=True.

## Running Tests

The local PostgreSQL user needs permission to create the test database.

```bash
python manage.py test
```

## Implemented Features

- Custom user model
- JWT authentication with HttpOnly cookies
- Refresh token rotation
- Session revocation
- Password management
- User management
- Role-based access control for account management
- Administrative audit events
- Pagination, search and ordering
- Login throttling
