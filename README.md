# Shorecast  - Agentic AI Coastal Safety Platform

> A production-grade, multi-agent AI platform for real-time coastal safety, marine intelligence, and travel planning. 100% free-tier infrastructure.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 (App Router) + Tailwind CSS + MapLibre GL JS |
| Backend | FastAPI (Python 3.12, async) |
| AI Agents | Coastal crew (Dispatcher, Hydrographer, Naturalist, Concierge, Warden, Navigator). Groq narrates when a free key is set |
| Database | PostgreSQL 16 + PostGIS + pgvector |
| Cache | Redis 7 |
| Marine Data | Open-Meteo (free, no key needed) |
| Safety Alerts | GDACS public RSS when an event is near the coast. Missing feeds add no penalty |
| POI / Places | OpenStreetMap Overpass API |

## Quick Start

### Prerequisites
- Docker Desktop
- Node.js 20+
- Python 3.12+
- (Optional) Free Groq API key from https://console.groq.com

### 1. Start Infrastructure
```bash
docker-compose up -d
```
This starts Postgres+PostGIS+pgvector on :5432 and Redis on :6379.
The SQL migration runs automatically on first boot, seeding 10 Indian beaches.

### 2. Start FastAPI Backend
```bash
cd apps/api
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt

# Copy env and optionally add Groq key
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux

uvicorn main:app --reload --port 8000
```
Backend: http://localhost:8000
API Docs: http://localhost:8000/docs

### 3. Start Next.js Frontend
```bash
cd apps/web
npm install
npm run dev
```
Frontend: http://localhost:3000

## Features

###  Geospatial Dashboard
- MapLibre GL JS with OpenMapTiles (free, no billing)
- Color-coded beach suitability nodes (blue/orange gradient — colorblind friendly)
- Real-time suitability scores overlaid on map
- Click any beach for live telemetry panel

### Multi-agent crew
One question runs six agents and streams each step to the chat:
- **Dispatcher** reads the beach, the persona (swim, kids, surf, snorkel), and the task
- **Hydrographer** pulls hourly Open-Meteo waves, period, wind, UV, and model sea level
- **Naturalist** adds season and beach character from the catalog
- **Concierge** asks OpenStreetMap for stays and sights, and the local emergency list when needed
- **Warden** scores the hour and builds swim windows
- **Navigator** writes the brief. With `GROQ_API_KEY` it rewrites that brief. Without a key the brief is still the live numbers

The Warden then watches only the beaches you just asked about and pushes updates over the websocket. A saved itinerary is moved when the score drops under 45.

###  Voice Input
- Native Web Speech API (free, no external service)
- Speak: "Is Marina Beach safe tomorrow?" → agent responds with full analysis

### Session and alerts
- Each browser gets a session id and a token. Chat, itineraries, and the WebSocket require that pair.
- Alerts are delivered only to the session that registered the beach.
- A saved itinerary is moved once per hazard signature. A repeat of the same signature does not move it again.

###  Suitability Engine
Multi-variable weighted score (0-100):
- Wave height (35% weight) — Open-Meteo Marine API
- Tide level (25% weight) — Open-Meteo Marine API
- UV index (20% weight) — Open-Meteo Weather API
- Alert severity (20% weight) — only when a real feed such as GDACS reports one

## API Endpoints

```
GET  /                        # API info
GET  /docs                    # Interactive Swagger UI
GET  /health                   # Liveness
GET  /ready                   # Postgres, Redis, and worker mode
GET  /api/beaches             # Catalog. Scores are not live.
GET  /api/beaches/{id}        # Beach detail plus a live forecast when Open-Meteo responds
GET  /api/live/{id}           # Hourly windows and the forecast score
GET  /api/marine?lat=&lon=    # Marine and weather payloads, or an explicit unavailable body
POST /api/sessions            # Create a session id and token
GET  /api/sessions/history    # Restore the conversation and saved plans
POST /api/chat                # Crew reply. Requires X-Session-Id and X-Session-Token
POST /api/chat/stream         # SSE crew trace
GET  /api/itinerary/user/{session}
WS   /ws/alerts/{session}?token=
```

## Architecture

```
[Browser] ──SSE + WebSocket──► [FastAPI :8000]
                                    │
                         Dispatcher
                         ├── Hydrographer ──► Open-Meteo
                         ├── Naturalist   ──► beach catalog
                         ├── Concierge    ──► OpenStreetMap
                         ├── Warden       ──► forecast score, not an official bulletin
                         └── Navigator    ──► brief, optional Groq
                                    │
              Postgres (sessions, history, plans, watches, alerts, baselines)
              Redis is an optional forecast cache.
              A separate worker process polls watches and NOTIFYs the API.
```

## Environment Variables

Copy `.env.example` to `.env` in `apps/api/` and `apps/web/`.

| Variable | Default | Required |
|---|---|---|
| APP_ENV | development | Set `production` so `/ready` fails closed without Postgres and a real JWT_SECRET |
| DATABASE_URL | postgresql://shorecast:shorecast_secret@localhost:5432/shorecast | Required in production |
| PERSISTENCE | auto | `postgres` in production. `file` is the local fallback |
| SENTINEL_EMBEDDED | true | `false` in production. Run the worker instead |
| REDIS_URL | redis://localhost:6379/0 | Optional cache |
| GROQ_API_KEY | empty | Optional narration |
| JWT_SECRET | change-me | Required, and not the sample value, in production |
| ALLOWED_ORIGINS | http://localhost:3000,http://localhost:3001 | Comma-separated frontend origins |
| NEXT_PUBLIC_API_URL | http://localhost:8000 | Frontend build |

See `apps/api/.env.example`. Never commit `.env`.

## Production

1. Start Postgres and Redis: `docker compose up -d db redis`
2. Apply schema. `001_init_postgis.sql` loads the first time the database volume is created. The API applies `apps/api/db/migrations/003_operations.sql` on startup. That file does not need PostGIS.
3. Set `APP_ENV=production`, `PERSISTENCE=postgres`, `SENTINEL_EMBEDDED=false`, a private `JWT_SECRET`, and `ALLOWED_ORIGINS` to the real site origin.
4. API: `docker compose up -d api` or `uvicorn main:app --host 0.0.0.0 --port 8000` from `apps/api`.
5. Worker: `docker compose up -d worker` or `python -m workers.sentinel` from `apps/api`. The worker exits if Postgres is down. It checks active watches about every 10 minutes (`SENTINEL_INTERVAL_SECONDS`, default 600) and backs off after failures. The beach page refreshes the cached forecast about once a minute. A forecast change proposes an itinerary revision. The saved plan changes only when that session accepts it, unless `auto_apply` is set on the itinerary. Project status lives in `docs/PROJECT_STATUS.md`.
6. Frontend: `cd apps/web && npm ci && npm run build && npm run start`. Set `NEXT_PUBLIC_API_URL` before the build.
7. Probes: `GET /health` is liveness. `GET /ready` is 503 in production until Postgres is the store and `JWT_SECRET` is not the sample.

The watch worker and the API share Postgres. The worker publishes `shorecast_events`. The API listens and writes to the WebSocket for that session only. Alert signatures live in the `alerts` table, so a restart does not send the same alert again.

## Tests

```bash
cd apps/api
pip install -r requirements-dev.txt
pytest -q
```

GitHub Actions runs that suite against Postgres 16 and runs `npm run build` for the web app.

## Known limitations

- There is no live INCOIS swim bulletin. An empty official-advisory list is not an all-clear.
- GDACS is a disaster headline feed. It is labeled that way and does not replace the forecast score.
- If Open-Meteo fails and there is no cache younger than six hours, the crew returns no score.
- Missing UV, wind, or sea level are left blank. They are not filled with sample numbers, and they are not used as a penalty.
- Map and dashboard numbers from `beaches-data.ts` are catalog ratings. The live score is the beach panel and the chat.
- Nearby cards on a beach page are catalog copy. The crew asks OpenStreetMap when a question needs places.
- The file store is a single-machine development fallback. Production `/ready` rejects it.
- The rate limit is in memory for one API process.
- The WebSocket token is a query parameter so the browser can connect. Do not log request URLs.
- One open socket is kept per session. A second tab replaces the first.
- Groq is optional. Without a key, Navigator sends the structured brief unchanged.

## Data Sources (All Free)

| Source | Data | Cost |
|---|---|---|
| Open-Meteo | Wave height, tide, UV, temperature, wind | Free, no key |
| GDACS RSS | Cyclone and tsunami headlines near India | Free, no key |
| OSM Overpass | Hotels, restaurants, tourist attractions | Free |
| MapLibre + OpenMapTiles | Vector map tiles | Free |
| Groq Cloud | LLM inference (Llama 3.3 70B) | Free tier |
