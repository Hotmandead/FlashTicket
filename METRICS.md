# FlashTicket metrics

Measured numbers for Before (Phase 2 monolith) vs After (Phase 3 scaled). Do not invent values — fill from k6 / Postgres only.

| Metric                          | Before (Monolith) | After (Scaled) |
| ------------------------------- | ----------------- | -------------- |
| Max sustained RPS before errors | ~58 RPS (100 VUs, ~1% errors) |                |
| p99 latency at target RPS       | 30.01s (100 VUs)  |                |
| Error rate at peak concurrency  | 65.57% (1000 VUs) |                |
| DB connections at peak          | 16                |                |
| Overselling incidents           | 5 events with `counter_drift ≠ 0` (max drift 1,835) |                |

## Notes

- **Script:** `loadtest/ticket_drop.js` (same script for Before and After; left at `vus: 1000`, `duration: "5s"` for 3e)
- **Target RPS run:** 100 VUs — `http_reqs` ≈ 57.8/s; `http_req_failed` ≈ 0.98%; `http_req_duration` p(99) = 30.01s
- **Peak concurrency run:** 1000 VUs — checks 34.4% pass; purchase check 0/40; RPS collapsed to ~1.7; 40 complete / 960 interrupted iterations
- **Break mode:** SQLAlchemy pool exhaustion (`pool_size=5`, `max_overflow=5`) → ~30s `QueuePool` timeouts
- **DB connections at peak:** `pg_stat_activity` sampled during 1000-VU run → 16 (mostly `idle in transaction`)
- **Oversell SQL:** all 5 most recent `k6 ticket drop` events had `tickets_sold + remaining_tickets ≠ total_tickets` (e.g. event 7: sold 2000, remaining 9835, drift 1835). No event exceeded `total_tickets` row count (10k inventory + pool collapse limited absolute oversell).
- **Date:** 2026-08-03
