# Known issues

## P0

None left in the paths covered by pytest on 2026-12-21 (26 passed, 0 skipped).

Fixed: a missing UV index or model sea level was passed into the score as 0. Those readings are omitted, and a would-be SAFE result becomes PARTIAL. The live "now" hour is the India clock hour, not midnight. Windows can answer without a system zone database. An empty hotel search says OpenStreetMap named nothing.

## P1

- WebSocket auth is a 60-second single-use ticket. A long-lived `?token=` is rejected. Access logs redact `token=` and `ticket=`.
- Migration 004 and 005 were applied on the local portable Postgres. That cluster is outside the repo. There is still no hosted database.
- `worker_heartbeat.last_success` is process memory and does not survive a restart by itself.
- Playwright passed the catalog popup, Accept, Keep original, compare, chat memory, refused forecast, two-browser isolation, reconnect, and logout.
- There is no INCOIS or IMD machine feed. IMD documents JSON bulletins that require an API key and a JWT. INCOIS data holdings are file downloads, not a beach-alert API. Empty advisories do not mean the water is clear. The report links to https://incois.gov.in/ and https://mausam.imd.gov.in/.
- One socket per session. A second tab replaces the first.
- Rate limiting is in-memory and per process.
- The file-mode worker refuses to start. That is intentional. Local uvicorn still embeds the watch when `SENTINEL_EMBEDDED` is true.
- Phase 1 JSON files are not imported into Postgres.
- GDACS is a disaster headline. It does not replace the forecast number.
- Model sea-level minima are not port tides.
- Wind changes the hourly window and is not a term in the numeric composite.
- Asking for "Kovalam" without Tamil Nadu or Kerala returns both coasts. A Chennai or Tamil query keeps `tn_003`.

## P2

- The dashboard opens on the catalog map and a forecast overview. A live Open-Meteo reading loads only after Check forecast, so a catalog pin is never shown as today's conditions. Official feeds remain empty until a real bulletin arrives.
- Nearby cards on the beach page are catalog copy, not a fresh Overpass search.
- Overpass often returns no named place within the 8 second timeout.
- Undo after accept is stored in `versions` and is not a separate button.
- GitHub Actions still pins Node 20. The last green run warned that those actions move to Node 24.

## P3

- `apps/api/ml/` and `002_advanced_schema.sql` are local experiments. 003 does not read 002. Do not apply or commit them.
- `apps/web/components/emergency/` is untracked and is not on a tracked route.
- Google Places code is unused by the crew.
- MapLibre still points at `demotiles.maplibre.org`.

## Untracked files left alone

- `apps/api/ml/`
- `apps/api/db/migrations/002_advanced_schema.sql`
- `apps/web/components/emergency/`
- `run-frontend.bat`
- `run-frontend.ps1`
