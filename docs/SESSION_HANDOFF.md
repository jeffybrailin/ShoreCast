# Session handoff

Date: 2026-12-21

Repo: `C:\Users\Jeffy\OneDrive\Desktop\Shorecast`

Branch: `main`

Start SHA: `1eeafe7bf4844e7a1527ef6a4ee89853da2c3e81`

Pushed trust commit: `9d9bd57`. GitHub Actions run 50768332327 succeeded for that SHA. This file is in the later clock-hour commit on `main`. Read `git log -1` for that SHA. Do not treat `1eeafe7` or `9d9bd57` as the tip after this commit is pushed.

## What changed

Missing UV and sea level are no longer scored as zero. The present reading is the India clock hour, not the first hour of the series. `services/clock.py` falls back to UTC+05:30 when `Asia/Kolkata` is missing, and `tzdata` is in `requirements.txt`. Live reports carry `quality` and `hours`. `GET /api/compare` scores up to four catalog beaches. The Warden proposes an itinerary change and waits for accept. Follow-up "that beach" and "the visit" keep the focused beach. An empty hotel search says no name was invented. The saved plan is not rewritten when the user says to move the visit.

## What is working

`pytest`: 21 passed, 1 skipped. The skip is the Postgres roundtrip. `npm run build` succeeded earlier, 141 pages. Browser on `http://localhost:3001/chat`: Marina tomorrow morning, then Kudle plan, hotels, and move-to-tomorrow. Use `localhost`, not `127.0.0.1`, because CORS allows `http://localhost:3001`.

API is uvicorn on 127.0.0.1:8000. Next dev is on port 3001 without turbopack. Postgres and Redis are down, so the store is the file directory.

## What is incomplete

Itinerary Accept was not clicked. Migration 004 was not applied to Postgres. Playwright and the six viewport widths were not run. No public deploy. The WebSocket token is still a query parameter. There is no session-delete route. Scenarios 2, 9, and 10 were not run in the browser.

## Left untracked on purpose

`apps/api/ml/`, `apps/api/db/migrations/002_advanced_schema.sql`, `apps/web/components/emergency/`, `run-frontend.bat`, `run-frontend.ps1`.

## Next command

From `apps/api`, after this fix is committed:

`.\venv\Scripts\python.exe -m pytest -q --tb=line`

Then push `main` and read the new Actions run. Do not regenerate `apps/web/package-lock.json`.

## Files to read first

`docs/PROJECT_STATUS.md`, `apps/api/services/clock.py`, `apps/api/services/windows.py`, `apps/api/agents/crew.py`.
