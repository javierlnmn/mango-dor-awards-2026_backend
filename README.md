# Mango d'Or Awards — Backend

Django REST Framework backend. Dependency management with **Poetry**, linting/formatting with **Ruff** via **pre-commit**.

Development runs directly on your machine (no Docker). Docker is only used for production.

## Project structure

| App          | Responsibility                                                        |
| ------------ | --------------------------------------------------------------------- |
| `accounts`   | Custom user model, JWT auth, Google OAuth, email whitelist            |
| `common`     | Site-wide singleton parameters                                        |
| `nominees`   | Nominees of every type, their image, and per-type detail models       |
| `categories` | Award categories                                                      |
| `voting`     | `Vote` model, live state, boards, ballots and status actions          |

## Nominees

A nominee is anything that can be voted for. All nominees share one table — `Nominee` —
so votes, categories and the results ranking always point at a single model. The type is a
`NomineeType` choice on that model, and anything type-specific lives in an optional detail
model linked by a `OneToOneField`:

| Type     | Detail model    | Extra fields                                                        |
| -------- | --------------- | ------------------------------------------------------------------- |
| `person` | `PersonDetails` | age, gender, nationalities, education, experience, skills, languages, LinkedIn |
| `moment` | `MomentDetails` | date it happened, people involved (M2M to `person` nominees)        |
| `image`  | —               | fully described by the shared name, description and image           |

Every nominee, whatever its type, can have one image. The API also returns a WebP `thumbnail` of it, at most 500 px on its longest side.
`gender` and `nationalities` are plain text on `PersonDetails` — no lookup tables — with
`nationalities` holding a comma-separated list.

**Adding a nominee type:**

1. Add the choice to `NomineeType` — no migration needed, `choices` is not a DB-level change.
2. If it needs extra fields, add a detail model subclassing `NomineeDetails` (set `nominee_type`,
   add a `OneToOneField` to `Nominee`) and run `makemigrations`.
3. Register it in `NOMINEE_DETAILS` in `nominees/serializers.py` and in `DETAIL_INLINES` in
   `nominees/admin.py`. A type with no extra fields skips steps 2 and 3 entirely.

`NomineeSerializer` exposes the type-specific payload under a `details` key (`null` for types
without a detail model).

In the admin, the detail form depends on the type, so creating a nominee is a two-step flow:
pick the type and save, then the matching detail inline appears on the change page.

## Eligibility

A category declares which nominee type it accepts (`Category.nominee_type`) and holds the explicit
list of nominees running in it (`Category.nominees`, M2M). Only nominees on that list can be voted
for; anything else is rejected with a 400. The type acts as the constraint on the list — the admin
only offers nominees of the category's type, and mixed types are refused on save.

Voters get nominees only inside a category payload, under `nominees`, so locked categories keep their
nominees hidden too. The `nominees/` endpoint is for staff only.

## Live voting

Voting happens live, during the gala, and an admin drives it. There are no category or candidate pages: everybody
follows a single voting page.

- **Unlock datetime.** `SiteParameters` holds the datetime (in `Europe/Madrid` time) from which voting is unlocked.
  Before it, nothing can be opened.
- **One category at a time.** A staff user opens a category, closes it, reveals its results and then moves on to the
  next one. Each category goes through `locked → open → closed → revealed`. The admin can vote like anyone else.
- **Anonymous tally.** While a category is open, voters see its votes grow in real time, but the bars carry no nominee
  names. Names and the final ranking only appear on reveal.
- **Same rules per category.** Every voter gives 4, 2 and 1 points to three different nominees of the open category.
- **Navigation.** Voters can go back to past categories to see their results. They cannot go past the live one.
  The live category is the open or closed one; between categories, it is the last revealed one.

### Real-time updates

Clients poll the live state every 1–2 seconds. Server-Sent Events were discarded: with Gunicorn, each open stream
holds a worker, and without a pub/sub layer (e.g. Redis) the stream would still poll the database. For a group of
friends, polling gives the same feel with no extra infrastructure.

## Prerequisites

- Python 3.13 or higher
- Git
- Poetry — https://python-poetry.org/docs/

## Setup

1. **Clone the repository**

   ```bash
   git clone <your-repo-url>
   cd mango-dor-awards-2026_backend
   ```

2. **Install dependencies**

   ```bash
   poetry install
   ```

3. **Create your `.env`**

   ```bash
   cp .env.example .env
   ```

   Then fill in the values — at minimum `SECRET_KEY` and `GOOGLE_OAUTH_CLIENT_ID`.
   `.env` is git-ignored; never commit it.

4. **Install pre-commit Git hooks**

   ```bash
   poetry run pre-commit install
   ```

5. **Run database migrations**

   ```bash
   poetry run python manage.py migrate
   ```

   The SQLite database is created at `db/db.sqlite3`.

6. **Create an admin user**

   ```bash
   poetry run python manage.py createsuperuser
   ```

7. **Start the development server**

   ```bash
   poetry run python manage.py runserver
   ```

   - API: http://localhost:8000/api/v1/
   - Admin: http://localhost:8000/admin

## API endpoints

All routes are prefixed with `/api/v1/`.

| Prefix        | Endpoints                                                                       |
| ------------- | ------------------------------------------------------------------------------- |
| `auth/`       | `profile/`, `logout/`, `token/`, `token/refresh/`, `google-auth/`, `whitelist/` |
| `categories/` | `categories/`, `categories/{id}/`, `categories/{id}/image/`, `categories/order/` (writes: staff) |
| `nominees/`   | `nominees/`, `nominees/{id}/`, `nominees/{id}/image/` (staff)                   |
| `voting/`     | `live/`, `categories/{id}/board/`, `categories/{id}/ballot/`                     |
|               | `categories/{id}/open/`, `categories/{id}/close/`, `categories/{id}/reveal/` (staff) |

- `live/` — the unlock datetime, the id of the live category, `is_gala_finished` (every category is
  revealed) and `category_count`, which counts locked categories too. Clients poll it.
- `categories/{id}/board/` — voting status, voter count, the tally and the user's own votes. While the category is
  open or closed, tally entries carry `nominee: null`; once revealed, they carry the nominee id.
- `categories/{id}/ballot/` (`PUT`) — replaces the user's votes in the category with the given list of
  `{nominee, points}` in one transaction. Only allowed while the category is **open**.
- `open/`, `close/`, `reveal/` — move a category one step forward. Staff only.
- `categories/` writes (`POST`, `PUT`, `DELETE`) — staff only, and only while the category is **locked**. The slug
  comes from the name, and a new category goes to the end of the gala order. All nominees must match the
  category's `nominee_type`.
- `categories/order/` (`PUT`) — sets the gala order from the full list of category ids. Only locked categories can
  change their position.
- `nominees/` — staff-only create, update and delete. The type-specific `details` and each of their fields are optional, and are written in
  the same request when given. The type cannot change after creation. A nominee of a category that is not locked cannot be deleted.
- `image/` (`PUT`, multipart) — sets or replaces the category or nominee image.
- `auth/whitelist/` — staff only. `GET` lists the whitelisted emails, `DELETE whitelist/{id}/` removes one, and
  `POST` with `{"emails": [...]}` adds many at once in lowercase. It returns `added_emails` and the
  `skipped_emails` that were already in the list.

Locked categories are hidden from non-staff users in every endpoint above and in `categories/`. See
[Live voting](#live-voting).

## Production (Docker)

```bash
docker compose up --build -d
```

- `web` — Gunicorn on port `8000`, runs `migrate` on start; static files served by WhiteNoise.
- `media` — nginx serving `/media/` on port `80` (see `nginx-media.conf`).

Both services read the same `.env` file. Static files, media and the SQLite database live in
named volumes (`static_data`, `media_data`, `db_data`) so they survive rebuilds.

## Notes

- Formatting and linting are enforced by pre-commit hooks — run `pre-commit install` locally.
- Use `poetry run <command>` if you are not inside the Poetry shell.
- `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` are comma-separated lists in `.env`.
