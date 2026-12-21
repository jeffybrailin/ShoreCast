# Architecture

ShoreCast is a Next.js 15 app and a FastAPI process. The beach list is `apps/api/data/beaches_india.py` and the matching web catalog. The PostGIS seed in `001_init_postgis.sql` uses different ids and is not the live list.

## Agents

Dispatcher classifies the question and the beach. Hydrographer reads Open-Meteo marine and weather hours. Naturalist only speaks from catalog tags and the published season string. Concierge reads OpenStreetMap and the seeded emergency desk. Warden's number comes from `score_present_readings`. Navigator writes the reply and is the only caller of Groq. If `GROQ_API_KEY` is empty, the tool brief is the reply.

A missing measurement is left out of the weighted score. It is never stored as zero. The labels are "favourable forecast", "mixed forecast", "unfavourable forecast", "poor forecast", and "incomplete forecast". SAFE remains an internal category for a complete reading and is not a clearance.

`quality.status` is CURRENT, AGING, STALE, PARTIAL, or UNAVAILABLE. Official swim advisories are a separate list and stay empty until a real feed exists.

## Watch and plans

The watch scores active subscriptions. The default loop is 600 seconds, which matches the Open-Meteo memory cache window more closely than a 45 second poll. The beach page still refreshes every 60 seconds and should hit that cache. Failures use `next_delay`, capped at one hour, with jitter.

A threshold breach records one alert per signature. The itinerary gets `pending_proposal` and a copy of the original days. Accept is what calls the reschedule. `auto_apply` on the itinerary is the only path that changes the plan immediately.

## Store

`PERSISTENCE=auto` tries Postgres, then JSON files. `postgres` fails startup if migrate fails. Production ready-check fails closed on the file store. Tables live in `003_operations.sql`. Proposal columns are added by `004_itinerary_proposals.sql`. `005_session_controls.sql` adds `sessions.revoked_at` and hashed `ws_tickets`. Cross-process alerts use `LISTEN/NOTIFY` on `shorecast_events`. The embedded loop delivers in process and does not publish.

## Web

Chat uses SSE with `X-Session-Id` and `X-Session-Token`. The browser asks `POST /api/sessions/ws-ticket` for a 60-second single-use ticket and opens the socket with `?ticket=`. A query-string session token is rejected. Logout revokes or `DELETE /api/sessions` removes that session's rows. Compare and the timeline read the same live report as the beach page. Redis clients use RESP2 so Redis 5 does not need `HELLO`.
