URL Shortener requirements doc

#What is URL Shortener?
- URL Shortener is a digital tool or service that shortens a long, complex web address(URL), which is easy to share link.

## What are the functions of URL shortener?
- Link Redirect(302): Redirects incoming traffic on one address to another address. This is its primary function to redirect traffic from long address(URL) to short address(URL).
- Click Tracking and Data Analytics: They track metric variables such as the number of clicks, geographical locations or users, referring platform and the times of day traffic spikes occurs.

## Tech stack
- Django: Backend
- PostgreSQL: Database
- REACT + VITE : frontend
- authentication: jwt
- authorization: Django permissions
- rate limiting: djano rate limiting
- wsgi: gunicorn
- reverse proxy: nginx
- containerization: docker

## Future upgrades
- adding cache to database and request cache  through Redis
- analytic like click counter

# models:
- URL model:
  - id(uuid)(pk)
  - base_url(str)
  - short_code(str)(index)
  - user (FK to User, on delete CASCADE)
  - date_create(date)(auto_now_add)

- User model:
  - id(uuid)
  - name(str)
  - email(email)
  - is_staff(bool)
  - date_created(date)(auto_now_add)

- UserManager model:
  - create_user()
  - create_superuser()