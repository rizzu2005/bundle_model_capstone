CREATE TABLE IF NOT EXISTS legacy_import (
    id smallint PRIMARY KEY CHECK (id = 1),
    snapshot jsonb NOT NULL,
    active_cycle_id bigint REFERENCES cycles(id),
    imported_at timestamptz NOT NULL DEFAULT now()
);
