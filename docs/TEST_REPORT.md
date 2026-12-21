# Test report

Date: 2026-12-21

Command, from `apps/api`:

`.\venv\Scripts\python.exe -m pytest -q --tb=line`

Result: 26 passed, 0 skipped, 19 warnings, 37.6s.

`test_postgres_roundtrip_when_available` passed against portable Postgres on 127.0.0.1:5432. It applied 004 and 005, checked proposal defaults, concurrent `UPDATE`s, a new pool, and `delete_session`. A separate process restart kept a probe row and the new columns, then dropped only that probe table. `test_redis_ping_when_available` passed with RESP2.

Passed additions:

- `test_missing_uv_is_not_scored_as_calm_weather`
- `test_tomorrow_hours_survive_a_missing_zone_database`
- `test_live_report_scores_the_clock_hour_not_midnight`
- `test_follow_up_keeps_the_beach_and_admits_an_empty_hotel_list`
- `test_compare_intent_separates_the_two_kovalam_beaches`
- `test_worker_backoff_grows_and_then_caps`
- `test_compare_endpoint_returns_one_row_per_beach`
- Forecast-change journey now expects `itinerary_proposal`, scheduled items still present, then `accept_itinerary_proposal`

Frontend, from `apps/web`:

`npx tsc --noEmit` exited 0. `npm run build` (Next.js 15.3.0) compiled, ran the lint step, and generated 141 pages. The first build attempt failed while downloading Google fonts; the retry succeeded. `npm run lint` is still the interactive Next prompt when no ESLint config exists, so it was not left running. The build's lint step is the one that passed.

Browser, 2026-12-21, API on 127.0.0.1:8000 and Next on port 3001:

- `/api/ready` reported `worker_heartbeat.last_success` at `2026-12-21T09:11:02.998431+00:00` with no error. Store was the file fallback. Postgres and Redis were down.
- `/compare?ids=tn_001,tn_002,tn_003` showed Marina, Elliot's, and Tamil Nadu Kovalam as CURRENT favourable forecasts, with the official advisory column unavailable. The trade-off text said the lower wave is not a swimming clearance.
- `/beach/tn_001` at 390px showed ShoreTrust CURRENT, "favourable forecast", and the forecast timeline. `scrollWidth` did not overflow. `/beach/ka_003` rendered hour chips from Mon 00:00.

Playwright, from `apps/web`, `npx playwright test e2e/journeys.spec.ts`: 15 passed in 1.9m.

Passed: six widths with no page errors and overflow within 8px; catalog map popup; Kudle and Marina compare; family chat then "Still Kudle"; refused Open-Meteo with no score; Accept once; Keep original; two browser contexts; socket reconnect; logout then history 401.

Not run: a public URL. GitHub Actions for the e2e job runs on the push that contains this file.
- Postgres roundtrip
- A hosted URL

Scenario record:

| # | Scenario | Result |
| --- | --- | --- |
| 1 | Marina swim tomorrow morning | PASS in the browser on localhost:3001. Reply used Marina Beach, data quality CURRENT, Mon 15:00 (the India clock hour, UV 4, wave 0.76 m), Tuesday 06:00–09:00, and said a favourable number is not permission to swim. |
| 2 | Two-day Chennai family trip | NOT RUN. Family text selects the kids persona. |
| 3 | Marina, Elliot's, Kovalam | PASS in the browser for the Tamil Nadu ids, and PASS for the Chennai wording in the parser test. |
| 4 | Kudle, then hotels, then move to tomorrow | PASS in the browser. The plan was saved, the hotel turn stayed on Kudle and said OpenStreetMap named no hotels, and the move stayed on Kudle with Tuesday morning hours. The saved plan was not rewritten. |
| 5 | Hazardous fixture | PASS in pytest. One alert, one proposal, accept changes the plan, the original days are in `versions`. |
| 6 | Two sessions | PASS at the API. Not two browsers. |
| 7 | Restart | PASS for the file store inside the existing journey. Postgres skipped. |
| 8 | Open-Meteo down | PASS. The other named failures were not each simulated again. |
| 9 | 360 to 1440 | NOT RUN |
| 10 | Socket reconnect | NOT RUN. Missed alerts are in the alert table; the client does not yet pull them on reconnect. |
