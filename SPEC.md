# FlashTicket SPEC

Feature contracts for AI-assisted development. Lesson progress and **Active lesson** live in [README.md](README.md). Domain ERD lives in [ORM.md](ORM.md).

## How to use (for AI prompts)

1. Read README `## Current status` to learn which lesson is active.
2. Open the matching feature card below.
3. Implement **only** that card’s inputs, outputs, state changes, and errors.
4. Do not invent auth, pagination, admin APIs, or Phase 3 deps until the active lesson names them.
5. When the lesson is done, check off boxes and advance Active lesson in README (not here).

## Domain model

Entities: `User`, `Event`, `Ticket`. See [ORM.md](ORM.md).

- `events.remaining_tickets` is a denormalized counter (not derived from counting `tickets` rows) — intentional race surface.
- No auth: callers pass `user_id` where needed.

## Feature specifications

### F1 Health

| Field | Value |
| --- | --- |
| **Status / Lesson** | Done (1a) |
| **Endpoint** | `GET /health` |
| **Inputs** | None |
| **Expected outputs** | `200` — `{ "message": "OK", "status": "healthy" }` |
| **State changes** | None |
| **Error handling** | None (always succeeds if process is up) |
| **Constraints** | No DB dependency required |
| **Performance** | N/A (Phase 1) |

---

### F2 Create event

| Field | Value |
| --- | --- |
| **Status / Lesson** | Done (1c) |
| **Endpoint** | `POST /events` |
| **Inputs** | Body `EventCreate`: `{ "name": string, "total_tickets": int }` |
| **Expected outputs** | `201` — `EventRead`: `{ id, name, total_tickets, remaining_tickets, created_at }` where `remaining_tickets == total_tickets` |
| **State changes** | Insert one `events` row; set `remaining_tickets = total_tickets` |
| **Error handling** | `422` on validation failure (missing/invalid fields) |
| **Constraints** | No uniqueness on `name`; no ticket rows pre-created |
| **Performance** | N/A (Phase 1) |

---

### F3 Get event

| Field | Value |
| --- | --- |
| **Status / Lesson** | Done (1c) |
| **Endpoint** | `GET /events/{event_id}` |
| **Inputs** | Path: `event_id: int` |
| **Expected outputs** | `200` — `EventRead` |
| **State changes** | None |
| **Error handling** | `404` — `{ "detail": "Event not found" }` |
| **Constraints** | Returns current `remaining_tickets` (may be inconsistent under concurrent purchases) |
| **Performance** | N/A (Phase 1); Phase 3 may cache reads (F7) |

---

### F4 List user tickets

| Field | Value |
| --- | --- |
| **Status / Lesson** | Done (1c) |
| **Endpoint** | `GET /users/{user_id}/tickets` |
| **Inputs** | Path: `user_id: int` |
| **Expected outputs** | `200` — `TicketRead[]`: `{ id, event_id, user_id, purchased_at }` |
| **State changes** | None |
| **Error handling** | `404` — `{ "detail": "User not found" }` |
| **Constraints** | Empty list `[]` if user exists but has no tickets; no pagination |
| **Performance** | N/A (Phase 1) |

---

### F4a List users

| Field | Value |
| --- | --- |
| **Status / Lesson** | Done |
| **Endpoint** | `GET /users` |
| **Inputs** | None |
| **Expected outputs** | `200` — `UserRead[]`: `{ id, email, created_at }` |
| **State changes** | None |
| **Error handling** | None (always `200`; empty list `[]` if no users) |
| **Constraints** | Returns all users; no pagination, auth, or filtering |
| **Performance** | N/A (Phase 1) |

---

### F5 Purchase ticket

| Field | Value |
| --- | --- |
| **Status / Lesson** | TODO (1d) |
| **Endpoint** | `POST /events/{event_id}/purchase` |
| **Inputs** | Path: `event_id: int`; Body: `{ "user_id": int }` |
| **Expected outputs** | `201` — `TicketRead`: `{ id, event_id, user_id, purchased_at }` |
| **State changes** | Decrement `events.remaining_tickets` by 1; insert one `tickets` row (`event_id`, `user_id`) |
| **Error handling** | `404` — `"Event not found"`; `404` — `"User not found"`; `409` — `"Sold out"` when `remaining_tickets <= 0` before decrement; `422` on validation failure |
| **Constraints / intentional bugs** | Read-modify-write with **no** row lock (`SELECT FOR UPDATE`), no optimistic version column, no DB check constraint on `remaining_tickets >= 0`. Concurrent purchases may oversell. SQLAlchemy pool: `pool_size` / `max_overflow` ≈ 5 so pool exhaustion appears under load. |
| **Performance** | Phase 1: no SLO. Expect failures under Phase 2 load (pool timeouts, high p99, oversell). |

---

### F6 Load test (k6)

| Field | Value |
| --- | --- |
| **Status / Lesson** | TODO (2a–2c) |
| **Endpoint** | N/A — client script `loadtest/ticket_drop.js` against the API |
| **Inputs** | Script setup: create (or reuse) event with known inventory; VUs call F5 purchase ramp ~100 → 1,000 → 10,000 (or until machine dies) |
| **Expected outputs** | k6 summary: RPS, p99, error rate; operator notes where it breaks (errors, pool, CPU/mem) |
| **State changes** | Many `tickets` rows; `remaining_tickets` driven down (possibly negative / oversold vs ticket count) |
| **Error handling** | Record HTTP errors and timeouts; oversell check via SQL comparing `COUNT(tickets)` for event vs `total_tickets` / `remaining_tickets` |
| **Constraints** | Same script used for Before (2c) and After (3e); do not invent alternate scenarios unless asked |
| **Performance** | Fill [METRICS.md](METRICS.md) **Before** column (see Performance targets). Do not start Phase 3 until Before numbers exist. |

---

### F7 Scaled purchase path

| Field | Value |
| --- | --- |
| **Status / Lesson** | TODO (3a–3e) |
| **Endpoint** | Same public API as F3–F5; internals change behind the path |
| **Inputs** | Unchanged request shapes from F3–F5 |
| **Expected outputs** | Same success/error contracts as F3–F5 for clients; ticket issuance / fake email may complete asynchronously after `201` (3c) |
| **State changes** | Inventory updates become atomic (Redis lock / atomic decrement); cache invalidation on purchase; Celery task for post-purchase work; DB access via PgBouncer |
| **Error handling** | Same client-facing codes as F5 for sold-out / not-found; lock contention may increase latency but must not oversell |
| **Constraints** | Introduce one Phase 3 change per lesson (3a NGINX×2 → 3b Redis → 3c Celery/RabbitMQ → 3d PgBouncer + indexes → 3e remeasure). Do not start until F6 Before metrics exist. |
| **Performance** | Re-run **same** k6 script; fill METRICS.md **After**. Targets: survive the peak that broke Before; overselling incidents → `0`. |

## Performance targets

| Phase | Target |
| --- | --- |
| 1 (monolith) | No load SLO. Ship naive F5 + small pool so Phase 2 can break it. |
| 2 (Before) | Measure and record in METRICS.md: max sustained RPS before errors, p99 at target RPS, error rate at peak concurrency, DB connections at peak, overselling incidents. |
| 3 (After) | Relative to Before: higher sustained RPS; lower p99 at comparable load; overselling incidents = 0. Absolute numbers are yours from METRICS.md. |

Metrics table also summarized in README; numbers must be measured, not invented.
