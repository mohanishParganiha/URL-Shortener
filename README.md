# URL Shortener

A URL shortener built with Django and Django REST Framework. Started as a learning project for system design; features and changes will continue to be added over time.

## What I Learned

- Django URL routing.
- Django best practices for viewsets and serializers:
  - Layer separation: request handling by viewsets, data parsing and validation by serializers.
  - Viewset and serializer customization with custom `create`, queryset, and viewset hooks.
- API versioning with file-name versioning, URL versioning, and business logic separation.
- Authentication with JWT using `djangorestframework-simplejwt`.
- JWT access tokens, refresh tokens, rotation, and TTL.
- Base62 encoding with handling of duplicate `short_code` generation, retries, and transactional/atomic operations.
- URL redirection.

## Features

- Short URL generation using Base62 encoding with retry handling for collisions.
- Redirect on hit with automatic click logging (`URLEntryClickLog`).
- JWT authentication (access token, refresh token, rotation, TTL).
- API versioning (`_v1` suffixes for views, urls, and serializers).
- Interactive Swagger UI via `drf-spectacular`.

## Tech Stack

1. **Django** — backend framework.
2. **Django REST Framework** — API viewsets, serializers, and routing.
3. **djangorestframework-simplejwt** — JWT authentication.
4. **drf-spectacular** — OpenAPI schema and Swagger UI.
5. **SQLite** — temporary/development database.

## Prerequisites

- Python 3.x
- pip

## Getting Started

### Clone the repository

```bash
git clone https://github.com/mohanishParganiha/URL-Shortener.git
cd URL-Shortener
```

### Create and activate a virtual environment

```bash
python -m venv venv
```

On Windows:

```bash
venv\Scripts\activate
```

On macOS/Linux:

```bash
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

> Note: `gunicorn` is production-only and will not run on Windows. Use `python manage.py runserver` for local development.

### Run migrations

```bash
python manage.py migrate
```

### Start the server

```bash
python manage.py runserver
```

### View the API docs (Swagger UI)

Default local address: <http://localhost:8000/api/docs/v1>

## API Endpoints

| Method | Endpoint                 | Auth          | Description                            |
| ------ | ------------------------ | ------------- | -------------------------------------- |
| GET    | `/api/v1/urls/`          | JWT           | List your short URLs                   |
| POST   | `/api/v1/urls/`          | JWT           | Create a short URL                     |
| GET    | `/api/v1/urls/{code}/`   | Public        | Retrieve a URL and redirect            |
| PUT    | `/api/v1/urls/{code}/`   | JWT           | Update one of your URLs                |
| DELETE | `/api/v1/urls/{code}/`   | JWT           | Delete one of your URLs                |
| GET    | `/api/v1/url-click-analytic/` | JWT       | List click logs                        |
| POST   | `/api/v1/users/`         | Public        | Register a user                        |
| GET    | `/api/v1/users/me/`      | JWT           | Get the current user                   |
| POST   | `/api/v1/token/`         | Public        | Obtain an access + refresh token pair  |
| POST   | `/api/v1/token/refresh/` | Public        | Refresh an access token                |
| POST   | `/api/v1/token/verify/`  | Public        | Verify an access token                 |
| GET    | `/{short_code}/`         | Public        | Redirect to the original URL and log a click |

## Authentication

1. Register a user:

```bash
curl -X POST http://localhost:8000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "username": "user", "password": "secret"}'
```

2. Obtain a JWT token pair:

```bash
curl -X POST http://localhost:8000/api/v1/token/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "secret"}'
```

3. Create a short URL using the access token:

```bash
curl -X POST http://localhost:8000/api/v1/urls/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{"base_url": "https://example.com/some/long/path"}'
```

4. Visit the returned `short_code` (e.g. `http://localhost:8000/Ab3Xy9`) to be redirected and have the click logged.

## Project Structure

```text
URL-Shortener
|
|   .gitignore
|   AGENTS.md
|   db.sqlite3
|   LICENSE
|   manage.py
|   README.md
|   requirements.txt
|   URL Shortener requirements doc.md
|
+---config
|   |   asgi.py
|   |   settings.py
|   |   urls.py
|   |   wsgi.py
|   |   __init__.py
|
+---services_v1
|   |   base62_encoder_service_v1.py
|   |   __init__.py
|
\---url_shortener
    |   admin.py
    |   apps.py
    |   models.py
    |   serializers.py
    |   urls_v1.py
    |   views_v1.py
    |   __init__.py
    |
    +---migrations
    |   |   0001_initial.py
    |   |   __init__.py
    |
    +---tests
        |   tests_v1.py
        |   __init__.py
```

## Running Tests

```bash
python manage.py test
```

## Future Scope

- Adding a simple frontend.
- Containerization.
- Adding Redis caching for the database and requests.
- Adding Nginx for reverse proxying, rate limiting, and static file serving.
