-- Operational store for sessions, crew history, itineraries, watches, and alerts.
-- Plain PostgreSQL. PostGIS is not required for these tables.

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_active TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS messages (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    meta JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS messages_session_time ON messages(session_id, id DESC);

CREATE TABLE IF NOT EXISTS agent_runs (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    agent TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS agent_runs_session_time ON agent_runs(session_id, id DESC);

CREATE TABLE IF NOT EXISTS itineraries (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    title TEXT NOT NULL,
    destination TEXT NOT NULL,
    status TEXT NOT NULL,
    days JSONB NOT NULL,
    days_count INT NOT NULL,
    mutations JSONB NOT NULL DEFAULT '[]',
    last_hazard_sig TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS itineraries_session ON itineraries(session_id, created_at DESC);

CREATE TABLE IF NOT EXISTS watches (
    session_id TEXT NOT NULL,
    beach_id TEXT NOT NULL,
    name TEXT NOT NULL,
    state TEXT,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    persona TEXT NOT NULL DEFAULT 'swim',
    itinerary_id TEXT,
    last_sig TEXT,
    last_score DOUBLE PRECISION,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (session_id, beach_id)
);

CREATE TABLE IF NOT EXISTS alerts (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    beach_id TEXT NOT NULL,
    signature TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    score DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (session_id, beach_id, signature)
);

CREATE TABLE IF NOT EXISTS forecast_baselines (
    beach_id TEXT PRIMARY KEY,
    wave_m DOUBLE PRECISION,
    payload JSONB NOT NULL DEFAULT '{}',
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS worker_lease (
    id TEXT PRIMARY KEY,
    holder TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
