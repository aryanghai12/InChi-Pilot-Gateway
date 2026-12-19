# InChi Pilot Gateway — Backend Service

Application backend for the **InChi Pilot Gateway (v0.1)**, built with **Django 5.1** and **Django REST Framework (DRF)**. 
Provides authenticated session management, centralised Role-Based Access Control (RBAC), Supplier Registry, Product Catalogue, Evidence Metadata, Audit Logging, and Buyer Procurement Requirements.

---

## 1. Prerequisites

- **Python:** 3.11 or higher
- **Package Manager:** `pip` (v23.0+)
- **OS:** Windows, macOS, or Linux
- **Database:** PostgreSQL through `DATABASE_URL` (the root Docker Compose stack provides one). SQLite is an explicit local-only opt-in (`USE_SQLITE=True`); Django refuses to start if neither is set.

---

## 2. Quickstart & Local Setup

Follow these steps to set up the local backend environment from scratch:

### Step 1: Navigate to the Backend Directory
```bash
cd backend
```

### Step 2: Create a Python Virtual Environment
Creating an isolated virtual environment (`venv`) prevents dependency conflicts with global packages:

- **Windows (PowerShell):**
  ```powershell
  python -m venv venv
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv venv
  ```

### Step 3: Activate the Virtual Environment
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
  *(Note: If script execution is restricted on Windows, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first).*
- **Windows (Command Prompt):**
  ```cmd
  .\venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### Step 4: Install Dependencies
Upgrade `pip` and install all required packages specified in `requirements.txt`:
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Environment Variables Configuration (`.env`)

The backend reads environment variables from a `.env` file located in the `backend/` directory.

### Create `.env` from the provided template:
- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```
- **macOS / Linux:**
  ```bash
  cp .env.example .env
  ```

### Explanation of `.env` Parameters:

| Variable | Recommended Dev Value | Description |
| :--- | :--- | :--- |
| `DJANGO_SETTINGS_MODULE` | `config.settings` | Points to the Django settings package. |
| `SECRET_KEY` | *(a long random string; required)* | Cryptographic signing and session security. **Required:** Django will not start without it. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Never commit a real key. |
| `DEBUG` | `False` (default) | Secure default. Set `True` only on your own machine while developing; must stay `False` anywhere shared. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,testserver` | Comma-separated list of hostnames allowed to access the backend. |
| `DATABASE_URL` | `postgresql://<user>:<password>@localhost:5432/<dbname>` | PostgreSQL connection (default engine; has the audit-immutability trigger, TD-03). |
| `USE_SQLITE` | `False` | Set `True` (with `DATABASE_URL` empty) to use a local `db.sqlite3` for quick development only. |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Whitelists frontend origins (Next.js) for CSRF validation during state-mutating requests (`POST`, `PATCH`, `DELETE`). |
| `SESSION_COOKIE_AGE` | `28800` | Session lifetime in seconds (`28800` = 8 hours). |
| `SESSION_COOKIE_SECURE`| `False` | Set `False` for local HTTP development; set `True` in production for HTTPS. |
| `CSRF_COOKIE_SECURE` | `False` | Set `False` for local HTTP development; set `True` in production for HTTPS. |
| `ADMIN_URL_PATH` | `admin/` | Custom URL prefix for the restricted Django administration portal. |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

---

## 4. Database Setup & Initial Migration

Apply database migrations to create all database tables (custom user model, RBAC policies, supplier registry, product catalogue, evidence items, and audit trail):

```bash
python manage.py migrate
```

`migrate` also creates the `django_cache` table that the login throttle uses (Django `DatabaseCache`, TD-04, NEW-06), so all Gunicorn workers share one failed-login limit. If you ever restore a database without it, run `python manage.py createcachetable` (it is safe to run again). The Docker entrypoint runs it on every start.

---

## 5. Provisioning Initial Users (Decision D-12)

Per architectural decision **D-12**, public self-registration is disabled. All user accounts are provisioned by an administrator.

### Create the First Platform Administrator:
Run the custom management command to create a Platform Admin account:

- **Interactive prompt (prompts for password securely):**
  ```bash
  python manage.py create_platform_admin --email admin@inchi.local
  ```
- **Non-interactive / Scripted (useful for automation):**
  - **Windows (PowerShell):**
    ```powershell
    $env:INITIAL_ADMIN_PASSWORD="<your password>"; python manage.py create_platform_admin --email admin@inchi.local
    ```
  - **macOS / Linux:**
    ```bash
    INITIAL_ADMIN_PASSWORD="<your password>" python manage.py create_platform_admin --email admin@inchi.local
    ```

### Test accounts
Create further accounts as the Platform Administrator (Django admin or `POST /api/v1/auth/users/`), each with
a password you choose. Never publish or commit account passwords; there are no shared default credentials.

---

## 6. Running the Development Server

Start the Django development server:
```bash
python manage.py runserver 0.0.0.0:8000
```

- **Backend Root:** `http://localhost:8000`
- **API Base:** `http://localhost:8000/api/v1/`
- **Django Admin:** `http://localhost:8000/admin/`
- **Live OpenAPI schema and Swagger UI:** `http://localhost:8000/api/schema/` and `/api/docs/`. Sign in first (for example through the Django admin): both return 401 to anonymous requests. The committed contract is `docs/api/openapi.yaml`.

---

## 7. Running Automated Tests

Run the comprehensive unit and integration test suite to verify security, access control, and API contracts:

```bash
# Run all application tests (pytest also collects the readiness and demand tests.py files, see pytest.ini)
python -m pytest --ds=config.settings apps
python manage.py test apps

# Run specific app test suites:
python manage.py test apps.accounts    # M1: Auth, CSRF, RBAC isolation, session security
python manage.py test apps.registry    # M2 & M3: Suppliers, Products, Concurrency, Validations
```

---

## 8. API Architecture & Frontend Integration

The backend is configured for single-origin proxy integration with the Next.js frontend (`frontend/`):

1. **Single-Origin Proxy (`next.config.ts`):**
   The Next.js dev server on `http://localhost:3000` automatically proxies all `/api/:path*` requests to `http://localhost:8000/api/:path*`.
2. **CSRF Bootstrap:**
   Before authentication or mutating calls, frontend requests `GET /api/v1/auth/csrf/` to bootstrap the `csrftoken` cookie.
3. **Session Authentication:**
   `POST /api/v1/auth/login/` authenticates credentials and establishes an `HttpOnly` session cookie (`sessionid`).
4. **Standard Error Schema:**
   Every API error response follows the standard envelope:
   ```json
   {
     "code": "validation_error",
     "message": "Descriptive reason for failure",
     "field_errors": { "field_name": ["Specific validation message"] },
     "correlation_id": "uuid-v4-string"
   }
   ```
5. **DRF Pagination Envelope:**
   List endpoints return standard paginated structures:
   ```json
   {
     "count": 10,
     "next": null,
     "previous": null,
     "results": [ ... ]
   }
   ```

---

## 9. Codebase Structure

```
backend/
├── ai_matching/               # AI matching engine scaffolding (Alok Tiwari)
├── apps/
│   ├── accounts/              # M1: Custom User, RBAC policy.py, permissions, auth views
│   ├── audit/                 # M10: Immutable AuditEvent model & record_event service
│   ├── dashboard/             # M8: Summary metrics and dashboard aggregation
│   ├── demand/                # M5: Buyer requirements, procurement criteria & status gates
│   ├── matching/              # M6 & M7: Matching run orchestration & selectors
│   ├── opportunities/         # M9: Commercial pipeline & accepted match stages
│   ├── readiness/             # M4: China-readiness assessments
│   └── registry/              # M2 & M3: Supplier registry, product catalogue, evidence items
├── config/
│   ├── exceptions.py          # Central DRF exception handler & error envelope
│   ├── settings.py            # Main Django configuration
│   ├── urls.py                # Top-level API routing & mounting
│   └── wsgi.py
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```
