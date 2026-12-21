# Development roadmap

Do these in order. Do not start the research items while WP-17, WP-19, or WP-22 are open.

1. Click through `/beach/tn_001`, `/compare?ids=tn_001,tn_002,tn_003`, and an itinerary proposal in the browser.
2. Apply migration 004 on Postgres and re-run the roundtrip test.
3. Add Playwright for the ten scenarios in `TEST_REPORT.md`, using the forecast fixture rather than live Open-Meteo.
4. Replace the query-string WebSocket token and add session deletion.
5. Choose a WebSocket-capable API host and a Postgres host. Deploy only after their current free-tier limits are read. Record real URLs.
6. Point MapLibre at an attributed tile host.
7. Replace the dashboard hero with the beach the user last opened, its ShoreTrust state, and any pending proposal.

## Research backlog

These are not implemented. No accuracy number is claimed.

### ShorePredict

Problem: the hourly score has not been checked against later observations. Data: a stored forecast and a later analysis field, which Open-Meteo does not give us as a verified observation. Feasibility: low until an observation feed exists. Benefit: fewer over-confident windows. Limitation: a backtest on the same model is not an observation. Validation: score dates that already happened and compare to an independent gauge. Effort: months. Cost: storage only if the feed is free. Safety: do not publish a probability as a clearance.

### ShoreTwin

Problem: there is no per-beach shoreline model. Data: surveyed bathymetry and a local tide gauge. Feasibility: low on the free stack. Benefit: better than a single wave height. Limitation: a grid copied from a global model is not a twin. Validation: hold out gauge sites. Effort: a research project. Cost: unknown and likely not free. Safety: do not show a twin as a lifeguard.

### ShoreCommunity

Problem: travelers want to report what they saw. Data: opted-in reports. Feasibility: medium. Benefit: context the model misses. Limitation: reports are not measurements. Validation: rate limits, abuse review, and a visible "community report" label. Effort: a few weeks after accounts exist. Cost: the database we already need. Safety: never mix a report into the Warden number.

### ShoreEco

Problem: nesting and closures are only catalog sentences. Data: a state forest or fisheries notice with a licence to reuse. Feasibility: depends on the notice. Benefit: fewer invented rules. Limitation: a tag that says "turtle" is not a closure. Validation: quote the notice and the date. Effort: per state. Cost: none if the notice is public. Safety: if the notice is missing, say so.

### Historical forecast evaluation

Same constraint as ShorePredict. Store `fetched_at`, the hour, and the inputs. Do not invent the later observation.

### Beach-specific risk calibration

The same weights are used for every beach. Calibration needs local incident or gauge data we do not have. Do not fit weights to the editorial catalog scores.

### Observational data integration

INCOIS and IMD homepages are linked. No JSON feed is called, because none was verified as open and permitted.

### Multilingual assistance

Groq is asked to answer in the user's language and only when a key is set. The tool brief is English. A full translation pass needs review by a speaker.

### Offline progressive web app

`public/sw.js` exists and was not audited. Offline mode must show the last labeled forecast, not a fresh score.

### Browser push

Needs a permission prompt, a push service, and the same session isolation as the socket. Not started.

### Geospatial hazard drawing

No rip-current layer. Drawing one without a validated local field would be a false instrument.
