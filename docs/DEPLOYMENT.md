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

The API applies `003_operations.sql` and `004_itinerary_proposals.sql` on startup. PostGIS is not required for that schema. Do not apply `002_advanced_schema.sql`.

Run `uvicorn main:app --host 0.0.0.0 --port 8000` and, as a second process, `python -m workers.sentinel`. The default period is 600 seconds, with backoff after an error.

Build the web app with `NEXT_PUBLIC_API_URL` set to the public API origin.

## Host notes

The web app can sit on Vercel. The API needs a host that stays up for SSE and WebSockets and can run the worker. A free web dyno that sleeps will miss watches and drop sockets. Confirm the current free-tier rules before creating anything. Do not turn on billing from this repo.

`docker-compose.yml` is a local Postgres, Redis, API, and worker stack. The compose JWT is the development default because `APP_ENV` there is development. The API image sets production and will fail `/api/ready` until `JWT_SECRET` is overridden.

Map tiles are still the MapLibre demo style. Replace that host and keep the attribution before a public launch.

## Checks after a real deploy

Open the frontend URL, `GET /api/health`, `GET /api/ready`, one chat reply, one live beach, one compare, and a socket that receives only that session's alert. Record the URLs in `PROJECT_STATUS.md` only after those succeed.
