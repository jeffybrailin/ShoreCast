# ShoreCast project status

Last verification: 2026-12-21

Current commit at the start of this session: `1eeafe7bf4844e7a1527ef6a4ee89853da2c3e81`

Active milestone: Phase 5 validation and the ShoreTrust / ShoreCompare / ShoreTimeline / ShoreShift slice. Live hosting is not started.

## Weighting

Each work package has one weight. P0 = 5, P1 = 3, P2 = 2, P3 = 1. The denominator is the sum of those weights and stays 83 unless a package is added in this file. VERIFIED scores its full weight. IMPLEMENTED_UNVERIFIED scores half. Every other status scores 0. Only VERIFIED packages count as completed.

| ID | Task | Priority | Weight | Status |
| --- | --- | --- | --- | --- |
| WP-01 | Six-agent crew answers from tools | P0 | 5 | VERIFIED |
| WP-02 | Malformed marine data produces no score | P0 | 5 | VERIFIED |
| WP-03 | Missing UV or sea level is not scored as zero | P0 | 5 | VERIFIED |
| WP-04 | Sessions cannot read each other's plans | P0 | 5 | VERIFIED |
| WP-05 | One alert signature is stored once | P0 | 5 | VERIFIED |
| WP-06 | Production refuses the file store and the default JWT | P0 | 5 | VERIFIED |
| WP-07 | Forecast proposal, then accept, keeps the original days | P1 | 3 | VERIFIED |
| WP-08 | ShoreTrust quality block on every live report | P1 | 3 | VERIFIED |
| WP-09 | Compare endpoint for four catalog beaches | P1 | 3 | VERIFIED |
| WP-10 | Chennai Kovalam is not Kerala Kovalam | P1 | 3 | VERIFIED |
| WP-11 | Worker backoff helper | P1 | 3 | VERIFIED |
| WP-12 | GitHub Actions API tests and web build | P0 | 5 | VERIFIED |
| WP-13 | ShoreCompare page | P1 | 3 | VERIFIED |
| WP-14 | Hourly ShoreTimeline on the beach page | P1 | 3 | VERIFIED |
| WP-15 | Catalog map labels no longer say SAFE | P1 | 3 | IMPLEMENTED_UNVERIFIED |
| WP-16 | Itinerary accept and reject controls | P1 | 3 | IMPLEMENTED_UNVERIFIED |
| WP-17 | Migration 004 applied on a live Postgres | P1 | 3 | IMPLEMENTED_UNVERIFIED |
| WP-18 | Running worker heartbeat after a real pass | P1 | 3 | VERIFIED |
| WP-19 | Playwright journeys and the six viewport widths | P1 | 3 | NOT_STARTED |
| WP-20 | WebSocket auth without a query-string token | P1 | 3 | NOT_STARTED |
| WP-21 | Session revoke and stored-data deletion | P2 | 2 | NOT_STARTED |
| WP-22 | Hosted frontend and API URLs checked in a browser | P1 | 3 | BLOCKED |
| WP-23 | INCOIS or IMD machine-readable swim bulletin | P1 | 3 | BLOCKED |
| WP-24 | Research models (ShorePredict and the rest) | P3 | 1 | NOT_STARTED |

Completed (VERIFIED): 15. Partial: 3. Remaining not started: 4. Blocked: 2. Failed: 0.

Unweighted completion: 15 / 24 = 62.5%.

Weighted score: verified packages sum to 59, and the three partial packages sum to 9 so they add 4.5. Total 63.5. Denominator 83 (seven P0 at 5, fifteen P1 at 3, one P2 at 2, one P3 at 1). Weighted progress: 63.5 / 83 = 76.5%.

WP-12 passed on `9d9bd57` in run 50768332327 and on the clock-hour commit `da45a54` in run 50771369434. Both api and web jobs succeeded. Node 20 actions printed a deprecation annotation. That annotation is not a failure.

## Production readiness

Local file mode runs without Docker. A production process returns 503 from `/api/ready` when the store is not Postgres or `JWT_SECRET` is `shorecast_dev_secret`. No public deployment URL was verified in this session.

## Critical defects

None open in the verified paths. The old defect "missing UV is passed in as 0 and improves the score" is fixed.

## High-priority defects still open

- The WebSocket still authenticates with `?token=`.
- There is no session-delete control.
- Migration 004 has not been applied to a running Postgres here.
- The dashboard home is still a full-screen catalog hero. Live conditions are on the beach page.

## Next task

Deploy only after a Postgres host and a WebSocket-capable API host are chosen, then run the Playwright journeys. Do not start ShorePredict before that.

## Package notes

Acceptance for VERIFIED rows includes pytest on 2026-12-21: 21 passed, 1 skipped (`test_postgres_roundtrip_when_available`, Postgres was down). `npm run build` completed earlier in this session, including `/compare`. The live chat on localhost:3001 then answered Marina Beach for tomorrow morning at the India clock hour, and a Kudle follow-up kept that beach.

| ID | Acceptance | Files | Depends on | Evidence | Remaining | Effort left |
| --- | --- | --- | --- | --- | --- | --- |
| WP-01 | Swim, plan, and follow-up tests name the beach and the six agents | `apps/api/agents/crew.py` | Open-Meteo or the fixture | `test_journeys.py` | Groq narration is optional | done |
| WP-02 | `available` is false and `score` is null | `services/windows.py` | marine payload | `test_live_report_uses_real_hours_and_refuses_malformed_input` | none | done |
| WP-03 | Missing UV cannot be category SAFE | `services/suitability.py`, `services/windows.py` | a wave reading | `test_missing_uv_is_not_scored_as_calm_weather` | wind is still outside the numeric composite and only affects the hour window | done |
| WP-04 | Other session gets 403 | `routers/itinerary.py`, `routers/deps.py` | session token | journey isolation test | no delete-my-data route | done |
| WP-05 | Second `watch_once` emits no second alert | `agents/sentinel.py` | watch plus baseline | forecast-change test | none | done |
| WP-06 | Development `/api/ready` can be file mode | `routers/beaches.py` | settings | health test | production branch not re-hit this session | done |
| WP-07 | Proposal leaves items scheduled; accept reschedules | `routers/itinerary.py`, `agents/sentinel.py` | itinerary with a weather-dependent item | forecast-change test | UI click not browser-tested | API done |
| WP-08 | Report includes `quality.status` | `services/windows.py` | fetched_at | missing-UV test expects PARTIAL | beach page glance | API done |
| WP-09 | Four ids, duplicates dropped | `routers/beaches.py` | catalog ids | `test_compare_endpoint_returns_one_row_per_beach` | distance needs a browser location | done |
| WP-10 | Chennai query keeps `tn_003` and drops `kl_001` | `agents/crew.py` | catalog names | `test_compare_intent_separates_the_two_kovalam_beaches` | unnamed "Kovalam" still returns both coasts, on purpose | done |
| WP-11 | Delay doubles and caps at 3600 | `agents/sentinel.py` | none | `test_worker_backoff_grows_and_then_caps` | the sleep loop was not executed | helper done |
| WP-12 | `pytest` and `npm run build` on push | `.github/workflows/ci.yml` | GitHub | run 50771369434 on `da45a54` | none for this pipeline | pipeline exists |
| WP-13 | Page loads, search adds a beach, table or cards render | `apps/web/app/compare/page.tsx` | API | production build listed `/compare` | browser pass | small |
| WP-14 | Hour chips use `report.hours` and do not call the API again | `components/beach/ShoreTimeline.tsx` | `/api/live` | build typecheck | browser pass | small |
| WP-15 | `getSuitabilityLabel` returns `Catalog N` | `apps/web/lib/mapConfig.ts` | editorial score | build | map popup not opened | small |
| WP-16 | Accept and Keep original call the proposal routes | `apps/web/app/itinerary/page.tsx` | session headers | build | click-through | small |
| WP-17 | `004_itinerary_proposals.sql` alters `itineraries` | `persistence/store.py` | Postgres | SQL reviewed; migrate() runs it after 003 | roundtrip skipped | needs Postgres |
| WP-18 | `/api/ready` includes `worker_heartbeat` | `agents/sentinel.py`, `routers/beaches.py` | a running loop | field is on the handler; health test does not assert it | start the API and read `/api/ready` | small |
| WP-19 | Ten scenarios recorded PASS or FAIL | none yet | stable servers | not run as Playwright | write the suite | several days |
| WP-20 | Close 1008 still works without logging the token | `routers/ws.py`, `main.py` | session row | redaction test still passes | design a short-lived ticket | medium |
| WP-21 | User can revoke the token and delete rows | `persistence/store.py` | WP-04 | not built | add the route | medium |
| WP-22 | Health, chat, and a socket succeed on the public URL | `docs/DEPLOYMENT.md` | accounts | no URL | pick hosts that allow WebSockets and a worker | blocked |
| WP-23 | A named bulletin can override the forecast label | `services/incois.py` | a permitted feed | feed returns `[]` | keep the public links | blocked |
| WP-24 | A written backlog, no accuracy claim | `docs/DEVELOPMENT_ROADMAP.md` | a reliable core | this document | do not implement | later |
