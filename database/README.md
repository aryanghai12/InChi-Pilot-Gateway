# InChi database: start here

**Owner:** Vishal Chauhan, Data and Platform Services Engineer

This page links to everything about the InChi database. The tables that the application uses are defined in `backend/`, because Django keeps them next to the code that uses them. **Make database changes there, not in this folder's `apps/`.**

## Live database (used by the application)

PostgreSQL 17 with pgvector, run as the `db` service in [`docker-compose.yml`](../docker-compose.yml).

| Area | What it stores | Tables | Changes |
|---|---|---|---|
| Suppliers, products, evidence | Records, evidence documents, confirmed evidence failures | [models](../backend/apps/registry/models.py) | [migrations](../backend/apps/registry/migrations/) |
| Readiness | Assessments and their linked evidence | [models](../backend/apps/readiness/models.py) | [migrations](../backend/apps/readiness/migrations/) |
| Buyer requirements | Requirements and their version history | [models](../backend/apps/demand/models.py) | [migrations](../backend/apps/demand/migrations/) |
| Matching | Match runs, results and reviewer decisions | [models](../backend/apps/matching/models.py) | [migrations](../backend/apps/matching/migrations/) |
| Audit | Append-only history of actions | [models](../backend/apps/audit/models.py) | [migrations](../backend/apps/audit/migrations/) |
| Users | Accounts and roles | [models](../backend/apps/accounts/models.py) | [migrations](../backend/apps/accounts/migrations/) |

- **Demo data:** [`seed_demo`](../backend/apps/matching/management/commands/seed_demo.py) (synthetic only)
- **Dashboard queries:** [`queries.py`](../backend/apps/dashboard/queries.py)
- **Approved codes** (units, countries, categories): [`controlled_values.py`](../backend/apps/registry/controlled_values.py)

## Guides and evidence

| Document | Use it to |
|---|---|
| [Database diagram (ERD)](../docs/data/erd.md) | See how the tables connect |
| [Data dictionary](../docs/data/data-dictionary.md) | Look up any table or field |
| [Backup and restore guide](../docs/data/backup-and-restore.md) | Back up the database and get it back |
| [Restore evidence](../docs/data/application-restore-evidence.md) and [check script](../docs/data/check-backup-restore.sh) | See and repeat the restore test |
| [Performance check](../docs/data/performance-check.md) and [script](../docs/data/check_performance.py) | See how fast each screen is, and why no index was added |
| [Simultaneous-change tests](../backend/apps/registry/tests/test_simultaneous_changes.py) | See that two people editing at once do not overwrite each other |

**Migration notes** (what each change does to existing data): [requirement versions](../docs/data/ISSUE-008-migration-impact.md), [approved codes and origin](../docs/data/NEW-04-ISSUE-030-migration-impact.md), [evidence linked by ID](../docs/data/NEW-36-migration-impact.md), [scope of a confirmed failure](../docs/data/NEW-39-migration-impact.md)

## Latest changes (26 December 2026)

- **Product certificates:** stored as evidence linked to the product, not as a product field ([data dictionary](../docs/data/data-dictionary.md#registry_evidenceitem)).
- **Category codes:** the four inactive codes are confirmed.
- **Latest review of a product:** the dashboard and matching now always pick the same one, even when two reviews have the same time and version.
- No table, migration or index changed.

## Changes on 25 December 2026

- **Performance check of the live application:** fast at pilot size. The indexes suggested in the [Week 6 review](docs/week6-index-review.md) were tested and are not needed now.
- **Database diagram:** added for all application tables.
- **Dashboard history count:** more tests for [`earlier_completed_reviews()`](../backend/apps/dashboard/queries.py), and the [dashboard guide](../backend/FRONTEND_INTEGRATION_M9_M10_DASHBOARD_AUDIT.md) now describes it.
- No table, migration or index changed.

## Early design and prototype (Weeks 1 to 6)

Kept as a project record. The application does not use these files.

| Files | Content |
|---|---|
| [`docs/`](docs/) | Field mappings, first data dictionary, index review, first backup and test notes |
| [`apps/`](apps/) | Prototype models, migrations and tests. CI still runs the buyer-requirement tests |
| [`seed/`](seed/) | Synthetic sample data |
| [`config/`](config/), [`docker-compose.yml`](docker-compose.yml) | Prototype database connection. The setup guide is below |

---

> **The rest of this page is the original prototype setup guide.** To run the application, follow [`docs/IMPLEMENTATION.md`](../docs/IMPLEMENTATION.md) instead.

# InChi Pilot Gateway — Centralized PostgreSQL Database Configuration

This repository provides a centralized, reusable PostgreSQL database connection configuration using Docker Compose and Django. It is built for the **InChi Pilot Gateway** data platform to provide all backend engineers with a consistent, isolated, and persistent local database environment.

---

## 1. Architecture & Technology Stack

- **Backend Framework:** Python 3.12+ / Django 5.2 LTS
- **Database:** PostgreSQL 17 (Official image with pgvector support)
- **Database Driver:** `psycopg 3` (with binary wheels and pool support)
- **Containerization:** Docker Compose
- **Default Database Port:** `5432`
- **Volume Persistence:** Named Docker volume `inchi_postgres_data`

---

## 2. Project Directory Structure

```text
config/
    __init__.py          # Package initialization
    database.py          # Centralized, environment-driven database configuration module
    settings.py          # Django settings integrating the centralized database config
docker-compose.yml       # Docker Compose definition for PostgreSQL with healthcheck
.env                     # Local environment credentials (git-ignored, never committed)
.env.example             # Template containing placeholder credentials and documentation
requirements.txt         # Core Python dependencies (Django, python-dotenv, psycopg 3)
.gitignore               # Git ignore rules protecting .env and local caches
README.md                # Setup guide, container lifecycle, and architectural notes
```

---

## 3. Required Environment Variables

All database credentials and settings are read from environment variables. Do **not** hardcode credentials anywhere in source code.

| Variable | Description | Default Local Value |
|---|---|---|
| `DB_NAME` | PostgreSQL database name | `inchi_db` |
| `DB_USER` | PostgreSQL user | `inchi_user` |
| `DB_PASSWORD` | PostgreSQL password | `change_me` |
| `DB_HOST` | Database host | `localhost` |
| `DB_PORT` | Database port | `5432` |
| `DB_CONN_MAX_AGE` | Connection reuse duration in seconds | `60` |
| `DB_CONN_HEALTH_CHECKS` | Validate connection liveness before reuse | `True` |
| `DB_POOL_ENABLED` | Enable client-side connection pooling | `False` |

---

## 4. Prerequisites

1. **Docker Desktop** installed and running on your machine.
2. **Python 3.12+** installed.

---

## 5. Quickstart: Step-by-Step Developer Setup

### Step 1: Clone and Prepare Environment File
Copy the example environment template to create your local `.env`:
```powershell
cp .env.example .env
```
*(Verify that the database parameters match your local development environment).*

### Step 2: Install Python Dependencies
Create a virtual environment and install the required dependencies:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3: Start PostgreSQL with Docker Compose
Start the PostgreSQL container in detached mode:
```powershell
docker compose up -d db
```

### Step 4: Verify Container Health
Verify that the PostgreSQL container is running and healthy:
```powershell
docker compose ps
```
The status should indicate `Up` with `(healthy)`.

### Step 5: Verify Django Database Connection
Run a quick connectivity check from Python:
```powershell
python -c "import django, os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); django.setup(); from django.db import connection; connection.ensure_connection(); print('>>> Successfully connected to PostgreSQL!')"
```

### Step 6: Run Migrations
Apply Django migrations to the PostgreSQL database:
```powershell
python -c "import django, os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); django.setup(); from django.core.management import call_command; call_command('migrate')"
```

---

## 6. Docker Container Management & Lifecycle

- **Start Database:**
  ```powershell
  docker compose up -d db
  ```
- **Stop Database (without losing data):**
  ```powershell
  docker compose stop db
  ```
- **Restart Database:**
  ```powershell
  docker compose restart db
  ```
- **View Container Logs:**
  ```powershell
  docker compose logs -f db
  ```
- **Tear Down Containers (data volume preserved):**
  ```powershell
  docker compose down
  ```
- **Inspect Health Check Status:**
  ```powershell
  docker inspect --format='{{json .State.Health.Status}}' inchi_postgres
  ```

---

## 7. Persistent Storage & Volume Safety

Database files are stored in a dedicated named Docker volume:
```yaml
volumes:
  inchi_postgres_data:
    name: inchi_postgres_data
```
- Stopping (`docker compose stop`), restarting (`docker compose restart`), or shutting down (`docker compose down`) the container **preserves all database tables and records**.
- **Important:** Never run `docker compose down -v` unless you explicitly intend to destroy all local database data.

---

## 8. Connection Reuse (`CONN_MAX_AGE`) vs Connection Pooling

### Connection Reuse (`CONN_MAX_AGE = 60`)
- **How it works:** By default, Django opens and closes a new database socket for every incoming HTTP request. Setting `CONN_MAX_AGE = 60` keeps the connection open for up to 60 seconds per thread/worker.
- **Benefit:** Dramatically reduces TCP handshake, TLS negotiation, and PostgreSQL authentication overhead under request traffic.
- **Health Checks:** With `DB_CONN_HEALTH_CHECKS=True` (Django 4.1+), Django pings the socket before reusing it, gracefully reconnecting if the database container was restarted.

### Dedicated Connection Pooling (`psycopg_pool` vs `PgBouncer`)
- **`CONN_MAX_AGE` vs Connection Pooling:** `CONN_MAX_AGE` maintains persistent connections per worker thread, but does not share connections across concurrent threads or worker processes.
- **Client-Side Pooling (`psycopg_pool`):** Supported natively in Django 5.1+ via `OPTIONS: {"pool": True}`. If your workload requires sharing a pool of connections across threads within a process, enable `DB_POOL_ENABLED=True` in your `.env`.
- **Server-Side Pooling (`PgBouncer`):** For massive multi-worker deployments (hundreds of worker processes multiplexed into a small database pool), PgBouncer can be placed in front of PostgreSQL. For local development and pilot workloads, `CONN_MAX_AGE=60` with native `psycopg_pool` provides optimal performance without additional infrastructure.

---

## 9. Security Guidelines for Database Credentials

1. **Never Commit Secrets:** `.env` is excluded in `.gitignore`. Never use `git add -f` to force-add `.env`.
2. **Commit Only Templates:** All configuration additions must update `.env.example` with sanitized placeholder values only.
3. **Secure Sharing:** Production and staging credentials must be distributed via encrypted team password managers or deployment secret managers, never via git, email, or chat channels.

