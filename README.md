# Zahedan OS

Internal operational request management system for Zahedan Aluminum.

## Development status at `v0.1.0`

Step 14 is complete. The `feature/accounts` branch was merged into `main`
and tagged at `6b40bdc`. The next lesson is step 15, designing one customer
request with independently tracked items. Step 16 creates `orders`.
The operational request APIs and the Next.js frontend are planned.

### Agreed project apps

One modular Django backend shares a PostgreSQL database. The `zos` package
holds project settings. Only `accounts` is installed as a project app at this tag.

| App | Responsibility | First step |
| --- | --- | --- |
| `accounts` | Individual accounts, four business roles, JWT sessions and admin audit | Implemented through 14 |
| `orders` | Customer orders, purchases, office supply, items, state, ETA, ownership, history and retries | 15–16 |
| `deliveries` | Delivery method, protected recipient details, review, handover and dispatch | 28 |
| `communications` | Request conversations and optional item references | 46 |
| `notifications` | Event and message recipients, inbox and read state | 21, then 47–48 |
| `reports` | Role dashboards and manager summaries from shared authorized queries | 51 |

### Existing database contract

| Django model | PostgreSQL table | Migration |
| --- | --- | --- |
| `accounts.User` | `accounts_user` | `0001_initial` |
| `accounts.AuthSession` | `accounts_authsession` | `0002_authsession` |
| `accounts.AdminAuditEvent` | `accounts_adminauditevent` | `0003_adminauditevent` |

Use `settings.AUTH_USER_MODEL` for user foreign keys. The setting is
`"accounts.User"`. Admin audit rows use `actor_id`, `target_id`, `action` and
`created_at`. Account services manage credential versions and session
revocation. Owner reassignment on account changes is planned for step 44.

Use Django migrations to install or upgrade this project. The separate
`schema.sql` models the full target domain for an empty, isolated PostgreSQL
test cluster. **Never apply it to a Django-managed database.** Its triggers,
views and future tables are not part of this tag.

The local project folder above the Git root contains `START-HERE.md`,
the project instructions, PRD 2.0, Accounts handoff, roadmap and database
reference. Those external files are not included in a clone of this repository.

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
Set-Location -LiteralPath .\backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
Set-Location -LiteralPath .\zos
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

Create a local PostgreSQL database and configure its credentials
in `.env`. Generate independent values for SECRET_KEY and
JWT_SIGNING_KEY.

### 4. Apply migrations

```powershell
python manage.py migrate
```

### 5. Create a development superuser

```powershell
python manage.py createsuperuser
```

Use `manager` as the operational role for the initial development
administrator.

### 6. Run the development server

```powershell
python manage.py runserver
```

## Current API

Routes use `/api/v1/` and a trailing slash. The health endpoint is
`GET /api/v1/health/`. Accounts exposes CSRF, login, refresh, logout, a
profile, personal password change and manager-only user administration.
Use `GET /api/v1/auth/csrf/` first and update the CSRF header after login.
Keep JWTs in HttpOnly cookies. The planned requests prefix is
`/api/v1/requests/` even though the Django app will be named `orders`.

## API Documentation

- Swagger UI: http://127.0.0.1:8000/api/docs/
- ReDoc: http://127.0.0.1:8000/api/redoc/
- OpenAPI Schema: http://127.0.0.1:8000/api/schema/

Documentation routes are available in development with DEBUG=True.

## Running Tests

The local test role needs permission to create the test database.
Run these commands from `backend/zos` with the virtual environment active.
The Accounts suite has 28 tests including a concurrent last-manager case.
The standalone SQL checks and the 39 product acceptance criteria are separate.

```powershell
python manage.py test accounts -v 2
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
