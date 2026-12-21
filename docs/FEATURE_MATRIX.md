# Feature matrix

Checked against the source on 2026-12-16. Runtime means what a test or a local process actually did.

| Feature | Frontend | Backend | Database | External API | Tests | Runtime | Remaining |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Beach catalog | Dashboard, beach pages | `GET /api/beaches` from `beaches_india.py` | Not the PostGIS seed | None | Catalog scores are null | Build includes 130 beach pages | Editorial numbers are still on the cards, labeled Catalog |
| Live forecast | `LiveConditions` | `GET /api/live/{id}` | None | Open-Meteo | Hour fixture and malformed refusal | Not rechecked in the browser this session | Browser pass |
| ShoreTrust | `ShoreTrust.tsx` | `quality` on every report | None | Same forecast | PARTIAL when UV is missing | Same | Browser pass |
| ShoreTimeline | `ShoreTimeline.tsx` | `hours` on the report, max 48 | None | Same response, no second fetch | Build typecheck | Not clicked | Browser pass |
| ShoreCompare | `/compare` | `GET /api/compare` max 4 | None | One marine and weather call per beach | Four-id test | Build lists the route | Browser pass; no geolocation distance |
| Chat crew | `/chat` | SSE `/api/chat/stream` | Messages in the store | Open-Meteo, Overpass, GDACS, optional Groq | Swim, plan, follow-up | Fixture, not a live Groq call | Playwright |
| Itinerary | `/itinerary` accept and reject | Proposal then `accept` / `reject` | File JSON; Postgres columns in 004 | None | Proposal test then accept | UI not clicked | Postgres migrate; browser pass |
| Warden watch | Chat and alert banner | `watch_once`, default interval 600s | Watches, alerts, baselines, lease | Open-Meteo via cache | One alert, no repeat | Loop not started | Confirm heartbeat after a real pass |
| WebSocket | `useWebSocket` | `/ws/alerts/{id}?token=` | Session token hash | None | Owner receives, bad token closes | Not opened in a browser | Move the token off the query string |
| Official bulletins | Links in ShoreTrust limitations | `incois.py` returns `[]` | None | No feed | Empty advisories asserted | Same | Blocked on a permitted feed |
| Map | MapLibre demo style | Catalog coordinates | PostGIS seed is unused by the app | demo tiles | None | Not opened | Attribution and a non-demo tile host before production |
| Auth | localStorage session | Random token, sha256 at rest, 401 without it | `sessions` | None | 401 and 403 | Same | Expiry and deletion |
| Emergency page | Existing page | Seeded stations | Optional PostGIS seed | None | Not in this run | Unchanged | Do not present seed phones as live dispatch |
