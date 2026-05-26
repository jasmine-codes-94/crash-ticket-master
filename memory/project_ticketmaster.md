---
name: project-ticketmaster
description: API-only Django ticket reservation system built to experiment with concurrency
metadata:
  type: project
---

Django + Postgres + Redis ticketing service. No UI. Primary purpose is learning concurrency under load.

**Why:** Hands-on concurrency experimentation — user plans to simulate many concurrent users fighting over limited tickets.

**Stack:** Django 5, DRF, simplejwt, psycopg2, redis-py. Postgres + Redis run in Docker; Django runs locally.

**Concurrency mechanism:** Redis `SET NX EX 600` for atomic reservation (reserve endpoint); Postgres `WHERE status='AVAILABLE'` guard on confirm. PENDING state lives only in Redis (TTL-based expiry); Postgres only knows AVAILABLE and CONFIRMED.

**How to apply:** When suggesting changes, keep the concurrency story intact. New features should consider the Redis/Postgres split state model.

**Key files:**
- `booking/views.py` — reserve/confirm logic, the concurrency core
- `events/views.py` — filters PENDING tickets via Redis before returning available list
- `events/models.py` — Event and Ticket models (Ticket has `status`, `user`, `ticket_holder_name`)
- `events/management/commands/seed_db.py` — 5 events × 150 tickets, 3 test users (alice/bob/carol, pass1234)

**Setup:** `make setup` (docker up → migrate → seed → runserver)
