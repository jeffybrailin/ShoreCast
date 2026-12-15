# Shorecast 🌊 — Agentic AI Coastal Safety Platform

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

### 🗺️ Geospatial Dashboard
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

### 🎤 Voice Input
- Native Web Speech API (free, no external service)
- Speak: "Is Marina Beach safe tomorrow?" → agent responds with full analysis

### 🔐 Session Governance
- JWT auth with Redis-backed session tracking
- Anomalous location detection (>500km shift → force logout)
- Redis pub/sub for real-time alert broadcasting

### 📊 Suitability Engine
Multi-variable weighted score (0-100):
- Wave height (35% weight) — Open-Meteo Marine API
- Tide level (25% weight) — Open-Meteo Marine API
- UV index (20% weight) — Open-Meteo Weather API
- Alert severity (20% weight) — only when a real feed such as GDACS reports one

## API Endpoints

```
GET  /                        # API info
GET  /docs                    # Interactive Swagger UI
GET  /api/beaches             # List all beaches with suitability scores
GET  /api/beaches/{id}        # Beach detail with live marine data
GET  /api/live/{id}           # Hourly swim windows and the Warden score
GET  /api/marine?lat=&lon=    # Live marine + weather data for any coordinates
GET  /api/pois?lat=&lon=      # Nearby hotels, restaurants, attractions
POST /api/chat                # Non-streaming AI agent response
POST /api/chat/stream         # SSE streaming AI agent response
POST /api/auth/login          # JWT auth + session creation
POST /api/auth/location-update # Sentinel location anomaly check
GET  /health                  # Health check
```

## Architecture

```
[Browser] ──SSE + WebSocket──► [FastAPI :8000]
                                    │
                         Dispatcher
                         ├── Hydrographer ──► Open-Meteo
                         ├── Naturalist   ──► beach catalog
                         ├── Concierge    ──► OpenStreetMap
                         ├── Warden       ──► score + watch loop
                         └── Navigator    ──► brief, optional Groq
                                    │
                         Postgres + Redis when they are running.
                         Chat, watches, and itineraries also persist to JSON files.
```

## Environment Variables

Copy `.env.example` to `.env` in `apps/api/` and `apps/web/`.

| Variable | Default | Required |
|---|---|---|
| DATABASE_URL | postgresql://shorecast:shorecast_secret@localhost:5432/shorecast | No — the API keeps running and uses JSON files |
| REDIS_URL | redis://localhost:6379 | No — forecasts are cached in memory |
| GROQ_API_KEY | (empty) | No — Navigator still answers from the crew brief |
| JWT_SECRET | shorecast_dev_secret | Yes (change in prod) |
| NEXT_PUBLIC_API_URL | http://localhost:8000 | Yes |

## Data Sources (All Free)

| Source | Data | Cost |
|---|---|---|
| Open-Meteo | Wave height, tide, UV, temperature, wind | Free, no key |
| GDACS RSS | Cyclone and tsunami headlines near India | Free, no key |
| OSM Overpass | Hotels, restaurants, tourist attractions | Free |
| MapLibre + OpenMapTiles | Vector map tiles | Free |
| Groq Cloud | LLM inference (Llama 3.3 70B) | Free tier |
