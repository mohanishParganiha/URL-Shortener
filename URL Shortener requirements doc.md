# URL Shortener Requirements Document

A requirements specification for a URL shortener service built with Django and Django REST Framework.

**Document status:** v1.0 — mix of implemented functionality and planned features. Items are marked with status labels:

- ✅ **Implemented** — exists in the current codebase.
- 🚧 **Planned** — designed but not yet implemented.

## Overview

A URL shortener is a digital tool or service that shortens a long, complex web address (URL) into a short, easy-to-share link. Visiting the short link redirects the user to the original long URL.

## Goals

- Redirect traffic from a short URL to its original long URL (HTTP 302).
- Generate short, collision-resistant codes for every URL.
- Track and report click activity on each short link.
- Authenticate users with JWT and let each user manage their own links.

## Functional Requirements

| ID   | Requirement                                                                 | Status       |
| ---- | --------------------------------------------------------------------------- | ------------ |
| FR-1 | Accept a long URL and return a short code.                                   | ✅ Implemented |
| FR-2 | Redirect `/{short_code}/` to the original URL with HTTP 302.                 | ✅ Implemented |
| FR-3 | Generate short codes using Base62 encoding (6 characters).                  | ✅ Implemented |
| FR-4 | Handle short-code collisions with retries inside atomic/transactional writes. | ✅ Implemented |
| FR-5 | Log every click with a timestamp.                                            | ✅ Implemented |
| FR-6 | Track a click counter per short URL.                                         | ✅ Implemented |
| FR-7 | Authenticate users with JWT (access + refresh tokens, rotation, TTL).        | ✅ Implemented |
| FR-8 | Allow only authenticated users to create, update, and delete their own URLs. | ✅ Implemented |
| FR-9 | Allow public (unauthenticated) access to redirects.                          | ✅ Implemented |
| FR-10 | Version the API via `_v1` file suffixes and URL versioning.                  | ✅ Implemented |
| FR-11 | Expose an OpenAPI schema and interactive Swagger UI.                         | ✅ Implemented |
| FR-12 | Rate-limit API requests in the application (DRF throttling).                 | 🚧 Planned    |
| FR-13 | Rate-limit requests at the reverse-proxy layer (Nginx).                      | 🚧 Planned    |

## Non-Functional Requirements

| ID    | Requirement                                                                                       | Status       |
| ----- | ------------------------------------------------------------------------------------------------- | ------------ |
| NFR-1 | Redirects should resolve quickly; cache hot short-code lookups in Redis.                           | 🚧 Planned    |
| NFR-2 | Validate that submitted `base_url` values are well-formed HTTP(S) URLs and prevent open redirects. | 🚧 Planned    |
| NFR-3 | Store `SECRET_KEY` and other secrets in environment variables; never commit secrets to the repo.   | ✅ Implemented   |
| NFR-4 | Short codes must be unpredictable enough to not be easily enumerable.                              | 🚧 Planned    |
| NFR-5 | Scale horizontally behind Gunicorn + Nginx with a PostgreSQL database.                             | 🚧 Planned    |
| NFR-6 | Containerize the application with Docker for reproducible deployments.                             | 🚧 Planned    |
| NFR-7 | Restrict cross-origin access to the API to a configurable allow-list of origins (CORS).             | ✅ Implemented |
| NFR-8 | Protect cookie-based JWT authentication with CSRF protection (secure, HttpOnly, SameSite cookies).  | ✅ Implemented |

## Tech Stack

| Technology                | Purpose                            | Status       |
| ------------------------- | ---------------------------------- | ------------ |
| Django                    | Backend framework                  | ✅ Implemented |
| Django REST Framework     | API viewsets, serializers, routing | ✅ Implemented |
| djangorestframework-simplejwt | JWT authentication              | ✅ Implemented |
| drf-spectacular           | OpenAPI schema + Swagger UI        | ✅ Implemented |
| Base62 (pybase62)         | Short-code encoding                | ✅ Implemented |
| django-cors-headers       | CORS cross-origin headers          | ✅ Implemented |
| SQLite                    | Development database               | ✅ Implemented |
| PostgreSQL                | Production database                | 🚧 Planned    |
| React + Vite              | Frontend                           | 🚧 Planned    |
| Redis                     | Caching for database and requests  | 🚧 Planned    |
| Gunicorn                  | Production WSGI server             | 🚧 Planned    |
| Nginx                     | Reverse proxy, rate limiting, static files | 🚧 Planned    |
| Docker                    | Containerization                   | 🚧 Planned    |

### Rate Limiting

Rate limiting will be applied in **two layers**:

1. **Application layer (DRF throttling)** — `AnonRateThrottle` / `UserRateThrottle` limit requests per user or per IP on the API endpoints. 🚧 Planned
2. **Proxy layer (Nginx)** — `limit_req` limits traffic at the reverse proxy before it reaches the application. 🚧 Planned

## Data Model

- **URL model:**
  - `id` (uuid) (pk)
  - `base_url` (str)
  - `short_code` (str) (index)
  - `user` (FK to User, on delete CASCADE)
  - `date_create` (date) (auto_now_add)

- **URLEntryClickLog model:**
  - `id` (uuid) (pk)
  - `short_code` (FK to URL, on delete CASCADE)
  - `click_time` (datetime) (auto_now_add)

- **User model:**
  - `id` (uuid)
  - `name` (str)
  - `email` (email)
  - `is_staff` (bool)
  - `date_created` (date) (auto_now_add)

- **UserManager model:**
  - `create_user()`
  - `create_superuser()`

## API Endpoints

| Method | Endpoint                 | Auth    | Description                           |
| ------ | ------------------------ | ------- | ------------------------------------- |
| GET    | `/api/v1/urls/`          | JWT     | List your short URLs                  |
| POST   | `/api/v1/urls/`          | JWT     | Create a short URL                    |
| GET    | `/api/v1/urls/{code}/`   | Public  | Retrieve a URL and redirect           |
| PUT    | `/api/v1/urls/{code}/`   | JWT     | Update one of your URLs               |
| DELETE | `/api/v1/urls/{code}/`   | JWT     | Delete one of your URLs               |
| GET    | `/api/v1/url-click-analytic/` | JWT | List click logs                      |
| POST   | `/api/v1/users/`         | Public  | Register a user                       |
| GET    | `/api/v1/users/me/`      | JWT     | Get the current user                  |
| POST   | `/api/v1/token/`         | Public  | Obtain an access + refresh token pair |
| POST   | `/api/v1/token/refresh/` | Public  | Refresh an access token               |
| POST   | `/api/v1/token/verify/`  | Public  | Verify an access token                |
| GET    | `/{short_code}/`         | Public  | Redirect to the original URL          |

## Security

- Write operations (create/update/delete) require a valid JWT access token.
- Read and redirect operations are public.
- Users can only manage their own URLs.
- `base_url` must be a valid HTTP(S) URL to prevent open redirects.
- `SECRET_KEY` and other secrets must be provided via environment variables in production.
- **CORS** — cross-origin requests are restricted to an allow-list via `django-cors-headers`; `CORS_ALLOWED_CREDENTIALS` is enabled so the frontend can send cookies with requests.
- **CSRF** — `CsrfViewMiddleware` protects cookie-based JWT authentication; CSRF cookies are `Secure`, `HttpOnly`, and scoped to `SameSite` to mitigate CSRF and XSS attacks. `CSRF_TRUSTED_ORIGINS` must be set to the frontend origin.

## Deployment Architecture (Planned)

```text
Client
  |
  |  HTTPS
  v
Nginx  (reverse proxy, rate limiting, static files)
  |
  v
Gunicorn  (WSGI, multiple workers)
  |
  v
Django  (application, API + JWT auth)
  |
  |-- PostgreSQL  (persistent data)
  |-- Redis       (caching)
```

- Nginx terminates TLS, serves static assets, and rate-limits incoming traffic.
- Gunicorn runs the Django app with multiple workers.
- PostgreSQL is the production database.
- Redis caches frequent short-code lookups.
- Everything is packaged with Docker and deployed via Docker Compose.

## Future Scope

- Simple React + Vite frontend.
- Full containerization.
- Redis caching for database and request responses.
- Nginx reverse proxy, rate limiting, and static file serving.
- Additional analytics (geographical locations, referrer, platform, time-of-day trends).

## Out of Scope

- Geographic / referrer / device analytics (simple click count + timestamp only for now).
- URL expiry or cleanup of old short codes.
- Multi-tenancy or organization-level access control.
