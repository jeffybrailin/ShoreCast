# Feature matrix

Checked against the source on 2026-12-21. Runtime means what a test or a local process actually did.

| Feature | Frontend | Backend | Database | External API | Tests | Runtime | Remaining |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Beach catalog | Dashboard, beach pages | `GET /api/beaches` from `beaches_india.py` | Not the PostGIS seed | None | Catalog scores are null | Build includes 130 beach pages | Editorial numbers are still on the cards, labeled Catalog |
| Live forecast | `LiveConditions` | `GET /api/live/{id}` | None | Open-Meteo | Hour fixture and malformed refusal | Not rechecked in the browser this session | Browser pass |
| ShoreTrust | `ShoreTrust.tsx` | `quality` on every report | None | Same forecast | PARTIAL when UV is missing | Same | Browser pass |
| ShoreTimeline | `ShoreTimeline.tsx` | `hours` on the report, max 48 | None | Same response, no second fetch | Build typecheck | Not clicked | Browser pass |
| ShoreCompare | `/compare` | `GET /api/compare` max 4 | None | One marine and weather call per beach | Four-id test | Build lists the route | Browser pass; no geolocation distance |
| Chat crew | `/chat` | SSE `/api/chat/stream` | Messages in the store | Open-Meteo, Overpass, GDACS, optional Groq | Swim, plan, follow-up | Playwright family chat and refused forecast | Groq stays optional |
| Itinerary | `/itinerary` accept and reject | Proposal then `accept` / `reject` | File JSON and Postgres 004 | None | Proposal test; Playwright Accept and Keep original | Browser clicks passed | Hosted Postgres |
| Warden watch | Chat and alert banner | `watch_once`, default interval 600s | Watches, alerts, baselines, lease | Open-Meteo via cache | One alert, no repeat | Loop not started | Confirm heartbeat after a real pass |
| WebSocket | `useWebSocket` fetches a ticket | `/ws/alerts/{id}?ticket=` | `ws_tickets` hash, single use, 60s | None | Replay, expired, stranger, and `?token=` rejected | Playwright reconnect | none |
| Official bulletins | Links in ShoreTrust limitations | `incois.py` returns `[]` | None | No permitted feed | Empty advisories asserted | Same | Blocked until an IMD key returns a real bulletin |
| Map | Dashboard catalog map | Catalog coordinates | PostGIS seed is unused by the app | demo tiles | Playwright popup | Popup says catalog, not today's forecast | Attributed tiles before production |
| Auth | localStorage session plus Log out | Random token, sha256 at rest, revoke, delete | `sessions`, `005` | None | 401, 403, delete isolation | Playwright logout returns 401 for the old token | Hosted store |
| Emergency page | Existing page | Seeded stations | Optional PostGIS seed | None | Not in this run | Unchanged | Do not present seed phones as live dispatch |
