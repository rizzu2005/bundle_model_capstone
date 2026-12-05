CREATE TABLE IF NOT EXISTS cycles (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    started_at date NOT NULL,
    stock_kg numeric(14,3) NOT NULL CHECK (stock_kg > 0),
    birds integer NOT NULL CHECK (birds > 0),
    capital numeric(18,2) NOT NULL CHECK (capital > 0),
    current_day smallint NOT NULL DEFAULT 1 CHECK (current_day BETWEEN 1 AND 3),
    finished_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_cycle ON cycles ((true)) WHERE finished_at IS NULL;
CREATE TABLE IF NOT EXISTS cycle_days (
    cycle_id bigint NOT NULL REFERENCES cycles(id),
    day smallint NOT NULL CHECK (day BETWEEN 1 AND 3),
    completed_at timestamptz,
    PRIMARY KEY (cycle_id, day)
);
CREATE TABLE IF NOT EXISTS price_lists (
    weight_kg numeric(5,3) PRIMARY KEY CHECK (weight_kg > 0),
    price_rp numeric(12,2) NOT NULL CHECK (price_rp > 0)
);
INSERT INTO price_lists VALUES
    (0.6,26000),(0.65,28000),(0.7,30000),(0.75,32500),(0.8,34500),
    (0.85,37000),(0.9,39000),(0.95,41000),(1,43000)
ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS orders (
    id uuid PRIMARY KEY,
    cycle_id bigint NOT NULL,
    day smallint NOT NULL,
    recorded_on date NOT NULL,
    quantity integer NOT NULL CHECK (quantity > 0),
    weight_kg numeric(5,3) NOT NULL REFERENCES price_lists(weight_kg),
    price_rp numeric(12,2) NOT NULL CHECK (price_rp > 0),
    customer_name text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (cycle_id, day) REFERENCES cycle_days
);
CREATE INDEX IF NOT EXISTS orders_cycle_day ON orders (cycle_id, day);
CREATE TABLE IF NOT EXISTS stock_losses (
    id uuid PRIMARY KEY,
    cycle_id bigint NOT NULL,
    day smallint NOT NULL,
    kind text NOT NULL CHECK (kind IN ('shrinkage','mortality')),
    weight_kg numeric(14,3) NOT NULL CHECK (weight_kg > 0),
    birds integer NOT NULL CHECK ((kind = 'mortality' AND birds > 0) OR (kind = 'shrinkage' AND birds = 0)),
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (cycle_id, day) REFERENCES cycle_days
);
CREATE INDEX IF NOT EXISTS losses_cycle_day ON stock_losses (cycle_id, day);
CREATE TABLE IF NOT EXISTS predictions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cycle_id bigint NOT NULL,
    day smallint NOT NULL,
    inputs jsonb NOT NULL,
    result jsonb NOT NULL,
    model_file text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (cycle_id, day) REFERENCES cycle_days,
    UNIQUE (cycle_id, day, inputs, model_file)
);
