# Kris's Events

A locally-hosted, API-only Django ticketing service built to experiment with concurrency under load. No UI — interact entirely through HTTP requests.

## Stack

- **Django 5** + Django REST Framework — API layer
- **Postgres 16** (Docker) — persistent storage
- **Redis 7** (Docker) — pending ticket locks
- **JWT** — authentication via `djangorestframework-simplejwt`

## How it works

The interesting part is the reservation flow. When a user reserves a ticket, the app writes an atomic Redis `SET NX` key:

```
SET pending:{ticket_id} {user_id} NX EX 600
```

Because Redis is single-threaded, only one user can win a given ticket — the key either gets set or it doesn't. The hold expires automatically after 10 minutes with no cleanup job needed.

Confirmation then verifies ownership in Redis before writing to Postgres, with a `WHERE status='AVAILABLE'` guard as a second line of defense against races.

```
AVAILABLE → PENDING (reserve) → CONFIRMED (confirm)
                ↓ 10-min TTL expires
            AVAILABLE
```

## How to run and use it

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker (for Postgres and Redis)

### First-time setup

```bash
# 1. Create a virtual environment and install dependencies
uv venv ticketmaster
source ticketmaster/bin/activate
uv pip install -r requirements.txt

# 2. Copy the env file (defaults work out of the box with Docker)
cp .env.example .env

# 3. Start Postgres + Redis, run migrations, seed data, start the server
make setup
```

`make setup` is a one-shot command that runs in sequence:
1. Start Postgres + Redis containers and **wait until Postgres is ready to accept connections**
2. Run `makemigrations` + `migrate` to create the database tables
3. Seed the database
4. Start the dev server

After it completes, the server is running at `http://localhost:8000`.

The seed script creates:
- 5 events (Arctic Monkeys, Kendrick Lamar, Beyoncé, Radiohead, Daft Punk), each with 150 tickets across Floor / Section 100 / Section 200
- 3 test users: `alice`, `bob`, `carol` — all with password `pass1234`

### Subsequent runs

Data persists between restarts (Docker stores it in a named volume on your machine). You only need:

```bash
make up   # start Docker services (waits for Postgres to be ready)
make run  # start Django dev server
```

### Reset to a clean slate

To wipe all data and start fresh:

```bash
docker compose down -v   # stops containers and deletes the Postgres volume
make setup
```

### Makefile reference

| Command | What it does |
|---------|-------------|
| `make setup` | First-time: start Docker, wait for Postgres, migrate, seed, run |
| `make up` | Start Postgres + Redis, wait until Postgres is ready |
| `make down` | Stop containers (data is preserved) |
| `make migrate` | Run `makemigrations` + `migrate` |
| `make seed` | Seed events, tickets, and test users |
| `make run` | Start the dev server on port 8000 |

---

## API

All requests go to `http://localhost:8000`. Authenticated endpoints require `Authorization: Bearer <token>`.

### Login

```
POST /auth/login/
Body: {"username": "alice", "password": "pass1234"}
```

Returns `{"access": "<jwt>", "refresh": "<jwt>"}`. Use the `access` token in the `Authorization` header for protected endpoints.

### Browse events

```
GET /events/
```

Returns a list of all active events (name + ID only).

### Inspect an event

```
GET /events/{event_id}/
```

Returns event details plus all tickets that are currently available (PENDING tickets held by other users are hidden).

### Reserve a ticket

```
POST /booking/reserve/     [JWT required]
Body: {"ticket_id": "<uuid>"}
```

Places a 10-minute hold on the ticket. Fails immediately if the ticket is already held or confirmed.

### Confirm a purchase

```
POST /booking/confirm/     [JWT required]
Body: {"ticket_id": "<uuid>", "ticket_holder_name": "Alice Smith"}
```

Completes the purchase within the 10-minute window. `ticket_holder_name` is a display name printed on the ticket, independent of the account username. Only the user who reserved the ticket can confirm it.

### View your tickets

```
GET /tickets/              [JWT required]
```

Returns all tickets confirmed by the authenticated user.

---

## Example walkthrough

```bash
# 1. Log in
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"pass1234"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")

# 2. Browse events
curl http://localhost:8000/events/

# 3. Inspect an event (replace <event_id> with an ID from step 2)
curl http://localhost:8000/events/<event_id>/

# 4. Reserve a ticket (replace <ticket_id> with an ID from step 3)
curl -X POST http://localhost:8000/booking/reserve/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"ticket_id": "<ticket_id>"}'

# 5. Confirm the purchase (within 10 minutes)
curl -X POST http://localhost:8000/booking/confirm/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"ticket_id": "<ticket_id>", "ticket_holder_name": "Alice Smith"}'

# 6. View your tickets
curl http://localhost:8000/tickets/ \
  -H "Authorization: Bearer $TOKEN"
```
