CREATE TABLE IF NOT EXISTS stock_loss_day_totals (
    cycle_id bigint NOT NULL,
    day smallint NOT NULL,
    kind text NOT NULL CHECK (kind IN ('shrinkage', 'mortality')),
    weight_kg numeric(14,3) NOT NULL CHECK (weight_kg >= 0),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (cycle_id, day, kind),
    FOREIGN KEY (cycle_id, day) REFERENCES cycle_days
);

CREATE OR REPLACE VIEW stock_losses_effective AS
SELECT l.id::text AS id, l.cycle_id, l.day, l.kind, l.weight_kg, l.birds::bigint, l.created_at
FROM stock_losses l
WHERE NOT EXISTS (
    SELECT 1 FROM stock_loss_day_totals t
    WHERE (t.cycle_id, t.day, t.kind) = (l.cycle_id, l.day, l.kind)
)
UNION ALL
SELECT 'total:' || t.cycle_id || ':' || t.day || ':' || t.kind,
       t.cycle_id, t.day, t.kind, t.weight_kg,
       CASE WHEN t.kind = 'shrinkage' THEN 0 ELSE nullif(sum(l.birds), 0) END,
       t.updated_at
FROM stock_loss_day_totals t
LEFT JOIN stock_losses l USING (cycle_id, day, kind)
WHERE t.weight_kg > 0
GROUP BY t.cycle_id, t.day, t.kind;
