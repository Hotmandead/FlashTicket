# FlashTicket

High-volume event ticketing system built as a **crash & scale** portfolio project: ship a simple monolith, break it under load, then re-architect until it survives — with real before/after numbers.

## Goal

Learn (and demonstrate) how ticket-drop traffic exposes database pool exhaustion, latency spikes, and inventory race conditions — then fix them with load balancing, caching/locks, async workers, and connection pooling.

Feature contracts (inputs, outputs, state changes, errors, performance): see [SPEC.md](SPEC.md).

## Stack


| Phase | What's running                                                              |
| ----- | --------------------------------------------------------------------------- |
| 1     | FastAPI + SQLAlchemy (sync) + PostgreSQL (Docker Compose)                   |
| 2     | Same + k6 load tests                                                        |
| 3     | NGINX → 2+ FastAPI workers → Redis + Celery/RabbitMQ + PgBouncer + Postgres |




## How this repo is built (lessons)

Work is gated lesson-by-lesson. Finish one gate before the next.

### Lesson 0 — Repo & mental model

- [x] Create project, `git init`, `app/` + `loadtest/`
- [x] README describing goal + phases



### Phase 1 — Simple monolith

**Lesson 1a — Docker + health check**

- [x] `requirements.txt`, `Dockerfile`, `docker-compose.yml` (api + postgres)
- [x] `GET /health` returns 200

**Lesson 1b — Models & schemas**

- [x] `Event`, `Ticket`, `User` models
- [x] Race-prone `remaining` inventory field

**Lesson 1c — Event & ticket reads**

- [x] `POST /events` — create event with N tickets
- [x] `GET /events/{id}` — event + remaining inventory
- [x] `GET /users/{id}/tickets` — user's purchased tickets

**Lesson 1d — Naive purchase (intentionally wrong)**

- [x] `POST /events/{id}/purchase` — read-modify-write, no row lock
- [x] Small SQLAlchemy pool (`pool_size` / `max_overflow` ≈ 5) so exhaustion shows up under load



### Phase 2 — Stress until it fails

**Lesson 2a — k6 basics**

- [x] Install k6; write `loadtest/ticket_drop.js` (setup + purchase)

**Lesson 2b — Ticket-drop ramp**

- [x] Ramp ~100 → 1,000 → 10,000 VUs (or until the machine dies)
- [x] Note where it breaks (errors, p99, pool, CPU/mem)

**Lesson 2c — Before metrics**

- [x] Fill `METRICS.md` Before column + oversell SQL check
- [x] Do **not** start Phase 3 until Before numbers exist



### Phase 3 — Scale (one change at a time)

**Lesson 3a — NGINX + 2 FastAPI workers**  

- [x] NGINX load balancer routing to 2 FastAPI app containers

**Lesson 3b — Redis cache & locks**  

- [x] Redis cache for reads + distributed lock / atomic inventory on purchase  

**Lesson 3c — Async tasks**  

- [ ] Celery + RabbitMQ (issue ticket / fake email off the request path)  

**Lesson 3d — Database scaling**  

- [ ] PgBouncer + indexes on `event_id` / `user_id`  

**Lesson 3e — Remeasure**  

- [ ] Re-run the **same** k6 script; fill After metrics + CV bullet

## Target architecture (Phase 3)

```text
k6  →  NGINX  →  FastAPI × 2
                    ├─ Redis (cache + lock)
                    ├─ RabbitMQ → Celery (async ticket issuer)
                    └─ PgBouncer → PostgreSQL
```

Phase 1 is only: **Client → FastAPI → PostgreSQL**.

## Before / After metrics

Fill in `METRICS.md` as you measure (numbers must be yours).


| Metric                          | Before (Monolith) | After (Scaled) |
| ------------------------------- | ----------------- | -------------- |
| Max sustained RPS before errors | ~58 RPS (100 VUs) |                |
| p99 latency at target RPS       | 30.01s            |                |
| Error rate at peak concurrency  | 65.57% (1000 VUs) |                |
| DB connections at peak          | 16                |                |
| Overselling incidents           | 5 (counter drift) |                |




## CV bullet (draft after Lesson 3e)

> Designed and load-tested a ticketing platform (FastAPI/Postgres), identifying a bottleneck at ~X RPS; introduced Redis locking, PgBouncer, and async Celery workers, raising sustained throughput from X to Y RPS and cutting p99 from Xms to Yms.

Replace X/Y with real numbers from `METRICS.md`.

## Current status

**Active lesson:** Lesson 3c — Async tasks