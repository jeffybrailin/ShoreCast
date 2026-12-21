# ShoreCast project status

Last verification: 2026-12-21

Checkpoint this session started from: `272877f`. Read `git log -1` after the docs commit.

Active milestone: database, session security, and Playwright are verified locally. Live hosting and official bulletins stay blocked.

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
| WP-15 | Catalog map labels no longer say SAFE | P1 | 3 | VERIFIED |
| WP-16 | Itinerary accept and reject controls | P1 | 3 | VERIFIED |
| WP-17 | Migration 004 applied on a live Postgres | P1 | 3 | VERIFIED |
| WP-18 | Running worker heartbeat after a real pass | P1 | 3 | VERIFIED |
| WP-19 | Playwright journeys and the six viewport widths | P1 | 3 | VERIFIED |
| WP-20 | WebSocket auth without a query-string token | P1 | 3 | VERIFIED |
| WP-21 | Session revoke and stored-data deletion | P2 | 2 | VERIFIED |
| WP-22 | Hosted frontend and API URLs checked in a browser | P1 | 3 | BLOCKED |
| WP-23 | INCOIS or IMD machine-readable swim bulletin | P1 | 3 | BLOCKED |
| WP-24 | Research models (ShorePredict and the rest) | P3 | 1 | NOT_STARTED |

Completed (VERIFIED): 21. Partial: 0. Remaining not started: 1 (WP-24). Blocked: 2 (WP-22, WP-23). Failed: 0.

Unweighted completion: 21 / 24 = 87.5%.

Weighted score: verified packages sum to 76. Denominator 83. Weighted progress: 76 / 83 = 91.6%. WP-22 and WP-23 stay at 0 until a public URL and a permitted bulletin exist.

WP-12 passed on `9d9bd57` in run 50768332327 and on the clock-hour commit `da45a54` in run 50771369434. Both api and web jobs succeeded. Node 20 actions printed a deprecation annotation. That annotation is not a failure.

## Production readiness

Local file mode runs without Docker. A production process returns 503 from `/api/ready` when the store is not Postgres or `JWT_SECRET` is `shorecast_dev_secret`. No public deployment URL exists. Portable Postgres 16 and Redis 5 are running outside the repo for tests. They are not a hosted deploy.

## Night stabilization pass

- Dashboard now distinguishes catalog information from a requested forecast. Stale, mismatched-hour, or unavailable data is not presented as current. Official-resource links are reachable independently of live forecast availability.
- Startup applies the existing migration sequence atomically behind a transaction-scoped PostgreSQL advisory lock so the API and Warden cannot race while creating the same schema objects.
- The API now reads the separate Warden process's latest pass via Redis. A missing, stale, or failed pass is reported as such instead of an API-local flag. This does not establish beach safety.
- Official links now go directly to INCOIS marine advisories and the IMD coastal bulletin. Public CAP material was investigated but cannot yet substitute for verified, current marine coverage.
- Independent local API run on PostgreSQL 16 and Redis 7: 37 tests passed, including concurrent startup and external heartbeat tests. A separate worker-side process wrote a live Redis heartbeat and a separate API-side process read it. PostgreSQL migration 004 and persisted itinerary fields were also verified across a real local restart. Nothing in these tests touches a hosted database.
- Three new Chromium forecast regressions passed across the dashboard, beach detail, and comparison. The production Next.js 15.5.31 build passed type/lint checks and rendered 141 pages.
- No production infrastructure or billing was activated; WP-22 and WP-23 are not closed by this pass.

## Critical defects

None open in the verified paths. The old defect "missing UV is passed in as 0 and improves the score" is fixed.

## High-priority defects still open

- Hosted dependencies are not yet authorized. The dashboard can ask for the selected beach’s real forecast, but must remain in catalog/unavailable mode if the backend cannot return it.
- There is no permitted INCOIS or IMD bulletin feed, so official advisories stay empty. That empty list is not an all-clear.
- No free always-on host is authorized for the API, worker, Postgres, and Redis together. A sleeping dyno would drop SSE and WebSockets. Billing was not turned on.

## Next task

Next milestone is WP-22: a free always-on API host that keeps SSE, WebSockets, Postgres, and the sentinel worker up, with an existing login and no new billing. Do not start WP-24. Do not publish a frontend whose API URL is localhost.

## Package notes

Acceptance for the new VERIFIED rows, 2026-12-21: pytest 26 passed, 0 skipped. `npm run build` compiled, lint-checked, and generated 141 pages. Playwright `e2e/journeys.spec.ts` 15 passed (viewports 360, 390, 430, 768, 1024, 1440). GitHub Actions run 50782773071 succeeded for `ec10aeb`: api, web, and e2e. https://github.com/jeffybrailin/ShoreCast/actions/runs/50782773071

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
| WP-15 | Popup says catalog guide, not today's forecast | `components/map/ShorecastMap.tsx` | catalog pins | Playwright map test at 390px | demo tiles remain | done |
| WP-16 | Accept reschedules once; Keep original preserves days | `app/itinerary/page.tsx` | family template | Playwright accept and keep tests | none | done |
| WP-17 | 004 columns survive a Postgres restart and concurrent updates | `004_itinerary_proposals.sql`, `store.py` | portable Postgres | `test_postgres_roundtrip_when_available` passed; process restart kept the schema | hosted Postgres | done locally |
| WP-18 | `/api/ready` includes `worker_heartbeat` | `agents/sentinel.py`, `routers/beaches.py` | a running loop | earlier file-mode heartbeat | none | done |
| WP-19 | Critical journeys at six widths, in CI | `apps/web/e2e/journeys.spec.ts`, `ci.yml` | file-mode API | 15 passed locally | GitHub e2e job on this push | done locally |
| WP-20 | Socket uses a 60s single-use ticket; `?token=` closes 1008 | `routers/ws.py`, `hooks/useWebSocket.ts` | session | pytest replay and stranger ticket; Playwright reconnect | none | done |
| WP-21 | Logout deletes owned rows; other sessions stay | `005_session_controls.sql`, `routers/sessions.py` | WP-04 | pytest isolation plus Playwright logout 401 | none | done |
| WP-22 | Health, chat, and a socket succeed on the public URL | `docs/DEPLOYMENT.md` | a free always-on host | no URL; Vercel account exists; no Fly CLI; billing left off | host that stays up for SSE and WSS | blocked |
| WP-23 | A named bulletin can override the forecast label | `services/incois.py` | a permitted feed | IMD JSON needs a key and JWT; INCOIS holdings are not a beach-alert API; feed stays `[]` | key plus one verified response | blocked |
| WP-24 | A written backlog, no accuracy claim | `docs/DEVELOPMENT_ROADMAP.md` | a reliable core | this document | do not implement | later |
