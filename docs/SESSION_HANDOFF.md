# Session handoff

Date: 2026-12-21

Repo: `C:\Users\Jeffy\OneDrive\Desktop\Shorecast`

Branch: `main`

Start SHA: `272877f`

## UI pass 2026-12-31

The dashboard opens on the catalog map, search, saved itineraries, and a forecast overview. A live Open-Meteo reading loads only after Check forecast. Catalog colours are labeled as catalog. Empty official feeds stay empty. Chat keeps suggested coastal questions and shows the six-agent sequence from the existing stream. The beach timeline charts the returned forecast hours. Settings lives at `/settings`. Itinerary proposals still wait for Accept or Keep original.

## What changed

Postgres 16 and Redis 5 run outside the repo. Migration 004 and 005 were applied. The roundtrip test and a process restart passed. Redis uses RESP2. WebSocket auth is a 60-second single-use ticket. Logout deletes the caller's rows. The catalog map popup, Accept, and Keep original were clicked in Playwright. Family outdoor activities can receive a forecast proposal. A development header can refuse Open-Meteo without inventing a score. CI has an e2e job.

## What is working

`pytest`: 26 passed, 0 skipped. `npx tsc --noEmit` exited 0. `npm run build` generated 141 pages. Playwright 15 passed, including widths 360, 390, 430, 768, 1024, and 1440.

Local API for browser tests must stay `PERSISTENCE=file` or the Playwright seed cannot see the JSON store. Do not point that process at Postgres while those tests run.

## What is blocked

No public URL. Vercel is logged in and can host the Next app only. Fly is not installed. Do not turn on billing. Do not deploy a frontend aimed at localhost. IMD bulletin JSON needs an API key and a JWT. INCOIS holdings are not a beach-alert feed. `official_advisories` stays empty. That is not an all-clear.

## Left untracked on purpose

`apps/api/ml/`, `apps/api/db/migrations/002_advanced_schema.sql`, `apps/web/components/emergency/`, `run-frontend.bat`, `run-frontend.ps1`.

Do not commit `apps/api/data/`, `.env`, the AppData Postgres or Redis binaries, or Playwright browsers.

## Next command

Run 50782773071 succeeded on `ec10aeb` (api, web, and e2e). https://github.com/jeffybrailin/ShoreCast/actions/runs/50782773071

Do not regenerate `apps/web/package-lock.json` with npm 11. CI uses npm 10.8.2 and Node 20.

## Files to read first

`docs/PROJECT_STATUS.md`, `apps/api/persistence/store.py`, `apps/api/routers/ws.py`, `apps/web/e2e/journeys.spec.ts`.
