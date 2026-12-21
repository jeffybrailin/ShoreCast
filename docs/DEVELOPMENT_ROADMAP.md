# Development roadmap

WP-17, WP-19, WP-20, and WP-21 are done locally. Do not start the research items while WP-22 is blocked.

1. Put the API, sentinel worker, Postgres, and Redis on a free host that stays awake for SSE and WebSockets. Use an account that already exists. Do not turn on billing. Record the public URL only after health, chat, and a socket succeed.
2. Keep the Next app unpublished until `NEXT_PUBLIC_API_URL` is that public origin. Vercel can build the frontend. It does not run this FastAPI worker.
3. If an IMD API key is issued, call one documented bulletin and store the body that comes back. Until then leave `official_advisories` empty.
4. Point MapLibre at an attributed tile host.
5. Replace the dashboard hero with the beach the user last opened, its ShoreTrust state, and any pending proposal.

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

INCOIS and IMD homepages are linked. IMD's JSON bulletin routes require a registered API key and a JWT (`https://api.imd.gov.in/public/index.php`). They were not called. INCOIS data holdings are downloads and visualisations, not a beach-alert feed. No bulletin is invented.

### Multilingual assistance

Groq is asked to answer in the user's language and only when a key is set. The tool brief is English. A full translation pass needs review by a speaker.

### Offline progressive web app

`public/sw.js` exists and was not audited. Offline mode must show the last labeled forecast, not a fresh score.

### Browser push

Needs a permission prompt, a push service, and the same session isolation as the socket. Not started.

### Geospatial hazard drawing

No rip-current layer. Drawing one without a validated local field would be a false instrument.
