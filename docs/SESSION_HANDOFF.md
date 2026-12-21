# Session handoff

Date: 2026-12-21

Repo: `C:\Users\Jeffy\OneDrive\Desktop\Shorecast`

Branch: `main`

Start SHA: `1eeafe7bf4844e7a1527ef6a4ee89853da2c3e81`

This file is part of the commit `feat: show forecast trust and wait before changing a plan` on `main`. Read `git log -1` for its SHA. Do not treat `1eeafe7` as the tip.

## What changed

Missing UV and sea level are no longer scored as zero. Live reports carry `quality`, `hours`, and a forecast label. `GET /api/compare` scores up to four catalog beaches. The Warden proposes an itinerary change and waits for accept, unless that itinerary has `auto_apply`. The default watch interval is 600 seconds. Migration 004 adds `pending_proposal`, `versions`, and `auto_apply`.

## What is working

`pytest`: 18 passed, 1 skipped, 27.61s. `npm run build`: success, 141 pages. The skip is the Postgres roundtrip.

## What is incomplete

Browser clicks for compare, timeline, and proposal buttons. Migration 004 on a real database. Playwright. A public deploy. Query-string WebSocket tokens. Session deletion.

## Left untracked on purpose

`apps/api/ml/`, `apps/api/db/migrations/002_advanced_schema.sql`, `apps/web/components/emergency/`, `run-frontend.bat`, `run-frontend.ps1`.

## Next command

From `apps/api`:

`.\venv\Scripts\python.exe -m pytest -q --tb=short`

Then open `http://127.0.0.1:3001/compare?ids=tn_001,tn_002,tn_003` with the API on port 8000.

## Files to read first

`docs/PROJECT_STATUS.md`, `apps/api/services/windows.py`, `apps/api/agents/sentinel.py`, `apps/api/routers/itinerary.py`, `apps/web/app/compare/page.tsx`.
