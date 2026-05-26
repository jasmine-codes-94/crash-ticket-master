# Kris's Events — Architecture Overview

## Summary
A locally-hosted, Docker-backed, API-only Django ticketing service. No UI. Built to experiment with concurrency under load.

**Scale assumptions:** A few hundred events; potentially many concurrent users.

---

## User Flow

1. **Login** → receive JWT
2. **Browse** → GET all events (name + ID only)
3. **Inspect** → GET a specific event (details + available tickets)
4. **Reserve** → hold a ticket for 10 minutes (PENDING)
5. **Confirm** → complete the purchase within the 10-minute window
6. **View** → GET all tickets owned by the user

---

## API

| Method | Endpoint | Auth | Body | Description |
|--------|----------|------|------|-------------|
| POST | `/auth/login/` | — | `{username, password}` | Authenticate; returns JWT |
| GET | `/events/` | — | — | All events: name + ID |
| GET | `/events/{event_id}/` | — | — | Event details + available tickets |
| POST | `/booking/reserve/` | JWT | `{ticket_id}` | Reserve a ticket (10-min hold) |
| POST | `/booking/confirm/` | JWT | `{ticket_id, ticket_holder_name}` | Purchase a reserved ticket |
| GET | `/tickets/` | JWT | — | All tickets owned by the user |

> `ticket_holder_name` is a display name printed on the ticket, independent of the user account.

---

## Ticket State Machine

```
AVAILABLE → PENDING (on /reserve) → CONFIRMED (on /confirm)
                ↓ (10-min TTL expires)
            AVAILABLE
```

- **AVAILABLE**: visible in event detail responses; can be reserved
- **PENDING**: held in Redis only; invisible to other users (cannot be reserved or confirmed by anyone else)
- **CONFIRMED**: written to Postgres; permanently owned

A user can only confirm a ticket they personally reserved.

---

## Concurrency Strategy

This is the core of the app. The key race condition: two users simultaneously trying to reserve the same ticket.

### Reserve — Redis atomic SETNX

Reservation uses Redis's atomic `SET NX` (set-if-not-exists):

```
SET pending:{ticket_id} {user_id} NX EX 600
```

- Key does not exist → reservation succeeds, TTL starts
- Key already exists → reservation fails (ticket is already held)

Because Redis is single-threaded, `SET NX` is atomic — only one user can win the reservation.

### Confirm — ownership check + guarded Postgres write

Confirmation must verify ownership before writing to Postgres:

1. `GET pending:{ticket_id}` → must equal the requesting user's ID
2. `UPDATE tickets SET status='CONFIRMED', ticket_holder_name=?, user_id=? WHERE ticket_id=? AND status='AVAILABLE'`
3. `DEL pending:{ticket_id}`

The `WHERE status='AVAILABLE'` guard in Postgres ensures at most one confirmation succeeds even if two requests somehow race past step 1. This is worth examining: what happens if the Redis TTL expires between steps 1 and 2?

---

## Components

### Django (4 apps)

- **accounts** — registration, login, JWT issuance
- **events** — serve event + ticket data (filters out PENDING tickets by checking Redis)
- **booking** — reserve/confirm logic; coordinates Redis and Postgres
- **tickets** — return all tickets owned by the authenticated user

### Postgres

Persistent store.

**users**

| Column | Type | Notes |
|--------|------|-------|
| `user_id` | UUID PK | |
| `username` | text | unique |
| `password_hash` | text | |

**events**

| Column | Type | Notes |
|--------|------|-------|
| `event_id` | UUID PK | |
| `name` | text | |
| `venue` | text | |
| `location` | text | |
| `date` | timestamp | |
| `duration` | interval | |
| `details` | text | |
| `active` | bool | |

**tickets**

| Column | Type | Notes |
|--------|------|-------|
| `ticket_id` | UUID PK | |
| `event_id` | UUID FK → events | |
| `status` | enum | `AVAILABLE` \| `CONFIRMED` |
| `user_id` | UUID FK → users | null until confirmed |
| `ticket_holder_name` | text | null until confirmed |
| `details` | text | seat, row, etc. |

> PENDING is not stored in Postgres — it lives in Redis only. Postgres status is either `AVAILABLE` or `CONFIRMED`.

### Redis

Ephemeral store for pending locks.

```
Key:   pending:{ticket_id}
Value: {user_id}
TTL:   600 seconds
```

Expiry is handled automatically by Redis — no cleanup job needed.

---

## Infrastructure

```
Client
  │
  ▼
Django (localhost:8000)
  ├── Postgres (Docker :5432) — persistent data
  └── Redis   (Docker :6379) — pending locks
```

Django runs locally (no container required for MVP). See `postgres.md` for connection details.
