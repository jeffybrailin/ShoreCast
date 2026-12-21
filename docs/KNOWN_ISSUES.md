# Known issues

## P0

None left in the paths covered by pytest on 2026-12-21 (21 passed, 1 skipped).

Fixed: a missing UV index or model sea level was passed into the score as 0. Those readings are omitted, and a would-be SAFE result becomes PARTIAL. The live "now" hour is the India clock hour, not midnight. Windows can answer without a system zone database. An empty hotel search says OpenStreetMap named nothing.

## P1

- WebSocket tokens are still on the query string. Access logs redact `token=`, and a bad token closes with 1008, but the URL can still leak.
- Migration `004_itinerary_proposals.sql` is applied by `PostgresStore.migrate` and was not executed here. Postgres was down, so `test_postgres_roundtrip_when_available` skipped.
- `worker_heartbeat.last_success` was observed once on the embedded file-mode worker. It is process memory and does not survive a restart by itself.
- `/compare` and the Marina timeline were opened in the browser. The itinerary Accept button and the Catalog map popup were not clicked.
- There is no INCOIS or IMD machine feed. Empty advisories do not mean the water is clear. The report links to https://incois.gov.in/ and https://mausam.imd.gov.in/.
- One socket per session. A second tab replaces the first.
- Rate limiting is in-memory and per process.
- The file-mode worker refuses to start. That is intentional. Local uvicorn still embeds the watch when `SENTINEL_EMBEDDED` is true.
- Phase 1 JSON files are not imported into Postgres.
- GDACS is a disaster headline. It does not replace the forecast number.
- Model sea-level minima are not port tides.
- Wind changes the hourly window and is not a term in the numeric composite.
- Asking for "Kovalam" without Tamil Nadu or Kerala returns both coasts. A Chennai or Tamil query keeps `tn_003`.

## P2

- The dashboard opens on a full-screen catalog hero. The useful forecast is on the beach page.
- Nearby cards on the beach page are catalog copy, not a fresh Overpass search.
- Overpass often returns no named place within the 8 second timeout.
- There is no button to delete a session.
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
