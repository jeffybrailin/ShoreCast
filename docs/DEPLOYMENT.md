# Deployment

No public URL was deployed in this session. Do not treat a local port as production.

## Local, without Docker

1. `python -m venv venv` inside `apps/api`, then `pip install -r requirements.txt`.
2. Copy `apps/api/.env.example` to `apps/api/.env`. Leave `PERSISTENCE=auto`. With Postgres down, the API logs a file fallback under `apps/api/data`.
3. `uvicorn main:app --host 127.0.0.1 --port 8000` from `apps/api`.
4. In `apps/web`, `npm ci` and `npx next dev --port 3001`. The npm script uses Turbopack. If `/chat` fails after a production build, delete `apps/web/.next` and start without `--turbopack`.
5. Leave port 3000 for other apps. `GET http://127.0.0.1:8000/api/health` and `GET /api/ready`.

`python -m workers.sentinel` exits unless the store is Postgres. The API process watches beaches itself while `SENTINEL_EMBEDDED=true`.

## Production shape

Set `APP_ENV=production`, `PERSISTENCE=postgres`, `SENTINEL_EMBEDDED=false`, a unique `JWT_SECRET`, and `ALLOWED_ORIGINS` to the real site origin. `/api/ready` returns 503 until Postgres is up and the JWT is not `shorecast_dev_secret`.

The API applies `003_operations.sql`, `004_itinerary_proposals.sql`, and `005_session_controls.sql` on startup. PostGIS is not required for that schema. Do not apply `002_advanced_schema.sql`. Redis clients speak RESP2 (`protocol=2`) so Redis 5 answers without `HELLO`.

Run `uvicorn main:app --host 0.0.0.0 --port 8000` and, as a second process, `python -m workers.sentinel`. The default period is 600 seconds, with backoff after an error. Set the same `SENTINEL_INTERVAL_SECONDS` and Redis URL on the API and worker. With `SENTINEL_EMBEDDED=false`, readiness exposes the latest Redis-backed worker pass: `current`, `failed`, `stale`, or `unavailable`. An unavailable or stale pass is not evidence of an active watch. API readiness alone does not certify worker health or beach conditions.

Build the web app with `NEXT_PUBLIC_API_URL` set to the public API origin.

## Host notes

Checked 2026-12-21. GitHub CLI is logged in as `jeffybrailin` with `repo` and `workflow`. Vercel CLI is logged in as `jeffybrailin`. Fly CLI is not installed. Nothing was deployed. Billing was not turned on.

The web app can sit on Vercel Hobby. That does not host this FastAPI process, the sentinel worker, Postgres, or Redis. A free web dyno that sleeps will miss watches and drop SSE and WebSockets. Publishing the frontend while `NEXT_PUBLIC_API_URL` is localhost would ship a broken origin. Do not create a paid project from this repo.

Exact blocker: there is no already-authorized free host that stays awake for all five processes. Local portable Postgres and Redis under the user AppData directory are for tests only and are not public.

`docker-compose.yml` is a local Postgres, Redis, API, and worker stack. The compose JWT is the development default because `APP_ENV` there is development. The API image sets production and will fail `/api/ready` until `JWT_SECRET` is overridden.

Map tiles are still the MapLibre demo style. Replace that host and keep the attribution before a public launch.

## Disposable stack check

The CI stack job starts an isolated Postgres and Redis, builds the API image and starts the API and a separate worker in production mode. It runs `python smoke_stack.py` inside the image with loopback networking on the Linux runner. The check waits for a current heartbeat, creates two disposable sessions, verifies streamed chat against saved history, sends synthetic notifications via Postgres to test isolation, and deletes both sessions. The job then stops its own database and requires HTTP 503 from readiness. This is local integration evidence only.

Existing volumes are preserved. Legacy migration 001 defines an incompatible `alerts` table. Keep it separate from migrations 003–005. If readiness reports an unavailable operational database, check connectivity and the presence of `alerts.session_id` and `alerts.signature` before routing traffic. Back up existing data before any schema conversion.

## Checks after a real deploy

Open the frontend URL, `GET /api/health`, `GET /api/ready`, one chat reply, one live beach, one compare, and a socket that receives only that session's alert. Record the URLs in `PROJECT_STATUS.md` only after those succeed.
