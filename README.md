# CollabDocs API

Backend API for CollabDocs: workspaces, collaborators, versioned documents, threaded comments, tags, and audit logs. Built with Django REST Framework and PostgreSQL. API only; use Postman as the client.

## Demo video

Link: https://drive.google.com/file/d/1mTOne_IaIJzpSqaQtiW1Pb8Ov-AZlH1a/view?usp=drive_link

## Tech stack

- Python 3
- Django 6.1
- Django REST Framework 3.18
- PostgreSQL (via psycopg 3)

## Setup

### 1. Clone the repository

```
git clone https://github.com/jifiriya/collabdocs.git
cd collabdocs
```

### 2. Create and activate a virtual environment

Windows:
```
python -m venv venv
venv\Scripts\activate
```

macOS / Linux:
```
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```
pip install -r requirements.txt
```

### 4. Create the PostgreSQL database

Create an empty database, for example `collabdocs`, using pgAdmin or:

```
psql -U postgres -c "CREATE DATABASE collabdocs;"
```

### 5. Configure environment variables

Copy `.env.example` to `.env` and fill in your own values. Never commit the real `.env`.

```
copy .env.example .env      (Windows)
cp .env.example .env        (macOS / Linux)
```

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for local development |
| `ALLOWED_HOSTS` | Comma-separated hosts, e.g. `localhost,127.0.0.1` |
| `DB_NAME` | PostgreSQL database name |
| `DB_USER` | PostgreSQL user |
| `DB_PASSWORD` | PostgreSQL password |
| `DB_HOST` | Database host, e.g. `localhost` |
| `DB_PORT` | Database port, e.g. `5432` |

### 6. Apply migrations

```
python manage.py migrate
```

The migrations apply cleanly on an empty database.

### 7. Run the server

```
python manage.py runserver
```

The API is served at `http://127.0.0.1:8000/`. All URLs end with a trailing slash.

## Postman

Import `CollabDocs.postman_collection.json` (in the repository root) into Postman. It has folders for Users, Workspaces, Documents, Comments, Tags, and Audit Logs, with sample bodies for every POST and PUT. Run the requests in order; ids are saved to collection variables automatically.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/users/` | Create a user |
| GET | `/api/users/{id}/` | Get a user by ID |
| POST | `/api/workspaces/` | Create a workspace; the owner is added as an admin member (atomic) |
| GET | `/api/workspaces/{id}/` | Workspace with member count |
| POST | `/api/workspaces/{id}/members/` | Add a member with a role (409 on duplicate) |
| GET | `/api/workspaces/{id}/members/` | List members with roles |
| GET | `/api/workspaces/{id}/summary/` | Document, member, and comment counts |
| POST | `/api/documents/` | Create a document and its first version (atomic) |
| PUT | `/api/documents/{id}/` | Update a document; saves a new version (atomic) |
| GET | `/api/documents/` | List documents; filter by `workspace`, `status`, `tag`, `search` |
| GET | `/api/documents/{id}/versions/` | All versions of a document, in order |
| GET | `/api/documents/{id}/stats/` | Version, comment, and contributor counts |
| POST | `/api/documents/{id}/tags/` | Add one or more tags to a document |
| POST | `/api/comments/` | Add a top-level comment or a reply |
| GET | `/api/comments/?document={id}` | Threaded comments for a document |
| POST | `/api/tags/` | Create a tag |
| GET | `/api/audit-logs/` | Audit logs; filter by `actor`, `date_from`, `date_to` |

## Key features

- **UUID primary keys** on all 8 models, with `TextChoices` for roles, statuses, and audit actions.
- **Transactions:** workspace creation with its admin member, and document save with its version, each run in a single `transaction.atomic()` block.
- **Signals:** a `post_save` signal on `Document` writes an `AuditLog` entry (`created` or `updated`) inside the same transaction.
- **Request logging middleware** (`config/middleware.py`): prints the method, path, status code, and time in milliseconds for every request.
- **Query optimisation:** `select_related`, `prefetch_related`, `Q` objects, `annotate()` and `aggregate()` with `Count`, and `values_list()`.
- **Error handling:** consistent `{"error": ...}` responses with 400, 404, and 409 where appropriate.

## Project structure

```
api/          models, serializers, views, signals, URLs
config/       settings, root URLs, request logging middleware
manage.py
requirements.txt
.env.example
```