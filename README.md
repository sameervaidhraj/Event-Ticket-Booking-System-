# Eventide — Event Ticket Booking

A full stack event discovery and ticket booking app built for the Incubyte Event Ticket Booking System assessment. Eventide pairs a responsive React SPA with a FastAPI REST API and a persistent SQLite database.

## What you can do

- Register and sign in with token based authentication.
- Discover upcoming events and filter by name, venue, category, date, and price.
- Reserve one or more seats; inventory is checked and decremented atomically.
- Review bookings and cancel before an event starts. Cancelling returns seats, and repeat or cross account cancellation is rejected.
- Use the administrator interface to create, edit, remove, and add seats to events.
- Run the app locally without a separately hosted database.

## Stack

- API: Python 3.10+, FastAPI, SQLAlchemy 2, Pydantic, SQLite, JWT (PyJWT), bcrypt password hashing.
- Web: React 19, Vite 8, Tailwind CSS 3, Lucide icons.
- Tests: pytest and FastAPI TestClient.

## Run locally

### 1. Start the API

From the project root, create an environment and install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set a private JWT secret before starting the service. The development fallback is only for a local kata:

```powershell
$env:SECRET_KEY = "replace-with-a-long-random-secret"
uvicorn app.main:app --reload
```

The API is at `http://127.0.0.1:8000`, interactive docs at `/docs`, and the health check at `/api/health`. SQLite creates `events.db` in the project directory on first run. To add sample events, open a second terminal in the project root and run `python scripts/seed_demo.py`.

### 2. Create an administrator

Public registration always creates a regular account. To use the event management screens, run this from the project root and follow the prompts:

```powershell
python scripts/create_admin.py
```

Sign in with that account. Everyone else can register from the app.

### 3. Start the web app

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The app uses `http://127.0.0.1:8000/api` by default. To point it to another API, set `VITE_API_URL` before `npm run dev` (for example, `http://localhost:8000/api`).

## Run the tests

From the project root:

```powershell
python -m pytest -q
```

The tests cover registration and login, protected admin routes, unique event codes, invalid and oversubscribed requests, price snapshots, seat inventory, search, ownership, cancellation, event updates, adding seats, and safe deletion. Latest local run: **7 passed**; see [test-report.md](test-report.md). This is a focused kata suite, not a claim of exhaustive coverage.

## Screenshots

Captured locally from the running application with sample events:

![Eventide event discovery](screenshots/discover.png)

![Eventide ticket selection](screenshots/ticket-selection.png)

## API overview

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register` | Public (regular account) |
| POST | `/api/auth/login` | Public |
| GET | `/api/events` | Public, upcoming events |
| GET | `/api/events/search` | Public, query/filter parameters |
| POST / PUT / DELETE | `/api/events[/{id}]` | Admin |
| POST | `/api/events/{id}/book` | Signed in |
| POST | `/api/events/{id}/add-seats` | Admin |
| GET | `/api/bookings/me` | Signed in |
| POST | `/api/bookings/{id}/cancel` | Booking owner |

Search parameters: `q`, `category`, `venue`, `date_from`, `date_to`, `min_price`, and `max_price`. Event create/update fields: `code`, `name`, `venue`, `category`, `starts_at` (ISO 8601), `price`, `seats_available`, `description`, and optional `image_url`.

## My AI Usage

**ChatGPT (Codex)** was used as a coding assistant for this assessment. It helped draft the backend behavior tests, API and data model, React interface, and documentation from the supplied PDF. The implementation was iterated against the assessment rules, with administrator account creation restricted to a setup script and seat decrements made conditional to protect inventory during concurrent bookings. AI made it faster to produce a complete first implementation; the test suite and local browser build were then used to check that implementation rather than treating generated code as automatically correct.

The `prompts/` directory contains the available conversation record for this session. Keep it with the source when submitting, and add any other assessment sessions in their original exported format.

## Development notes

The assessment requested a red-green-refactor workflow. The initial booking rules test run was red because the app did not exist; the tests were then implemented against the API and are currently green. The project directory was empty when work began, so no existing git history was available to preserve. Commit changes as you develop and include an AI co-author trailer in commits that use AI assistance, as requested by the assessment.

## Before deployment

Use a strong `SECRET_KEY`, configure an appropriate `DATABASE_URL`, restrict CORS to the deployed frontend origin, and serve the app over HTTPS. The default database and secret are intended only for local development.
