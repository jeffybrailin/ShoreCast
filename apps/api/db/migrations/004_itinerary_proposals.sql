-- Itinerary proposals and version history. Applied after 003_operations.sql.
ALTER TABLE itineraries ADD COLUMN IF NOT EXISTS pending_proposal JSONB;
ALTER TABLE itineraries ADD COLUMN IF NOT EXISTS versions JSONB NOT NULL DEFAULT '[]';
ALTER TABLE itineraries ADD COLUMN IF NOT EXISTS auto_apply BOOLEAN NOT NULL DEFAULT FALSE;
