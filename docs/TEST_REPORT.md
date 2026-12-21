# Test report

Date: 2026-12-16

Command, from `apps/api`:

`.\venv\Scripts\python.exe -m pytest -q --tb=short`

Result: 18 passed, 1 skipped, 16 warnings, 27.61s.

Skipped: `test_postgres_roundtrip_when_available`. `asyncpg.connect` could not reach Postgres, so migration 004 was not applied.

Passed additions:

- `test_missing_uv_is_not_scored_as_calm_weather`
- `test_compare_intent_separates_the_two_kovalam_beaches`
- `test_worker_backoff_grows_and_then_caps`
- `test_compare_endpoint_returns_one_row_per_beach`
- Forecast-change journey now expects `itinerary_proposal`, scheduled items still present, then `accept_itinerary_proposal`

Frontend, from `apps/web`:

`npm run build` (Next.js 15.3.0). Compiled, typecheck passed, 141 pages, including `/compare`.

Browser, 2026-12-21, API on 127.0.0.1:8000 and Next on port 3001:

- `/api/ready` reported `worker_heartbeat.last_success` at `2026-12-21T09:11:02.998431+00:00` with no error. Store was the file fallback. Postgres and Redis were down.
- `/compare?ids=tn_001,tn_002,tn_003` showed Marina, Elliot's, and Tamil Nadu Kovalam as CURRENT favourable forecasts, with the official advisory column unavailable. The trade-off text said the lower wave is not a swimming clearance.
- `/beach/tn_001` at 390px showed ShoreTrust CURRENT, "favourable forecast", and the forecast timeline. `scrollWidth` did not overflow. `/beach/ka_003` rendered hour chips from Mon 00:00.

Not run:

- Playwright
- The six viewport widths
- A second real browser session
- Live Open-Meteo in the browser during this report
- `npm run lint` as its own command (the build runs the Next lint step and it passed)
- Postgres roundtrip
- A hosted URL

Scenario record:

| # | Scenario | Result |
| --- | --- | --- |
| 1 | Marina swim tomorrow morning | NOT RUN in the browser. Dispatcher marks tomorrow morning and the reply refuses hours outside the horizon. |
| 2 | Two-day Chennai family trip | NOT RUN. Family text selects the kids persona. |
| 3 | Marina, Elliot's, Kovalam | PASS in the browser for the Tamil Nadu ids, and PASS for the Chennai wording in the parser test. |
| 4 | Kudle, then hotels, then move to tomorrow | NOT RUN as three chat turns. Follow-up focus is covered for "Is it safe for kids?". |
| 5 | Hazardous fixture | PASS in pytest. One alert, one proposal, accept changes the plan, the original days are in `versions`. |
| 6 | Two sessions | PASS at the API. Not two browsers. |
| 7 | Restart | PASS for the file store inside the existing journey. Postgres skipped. |
| 8 | Open-Meteo down | PASS. The other named failures were not each simulated again. |
| 9 | 360 to 1440 | NOT RUN |
| 10 | Socket reconnect | NOT RUN. Missed alerts are in the alert table; the client does not yet pull them on reconnect. |
