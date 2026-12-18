-- Retain existing transaction dates and audit timestamps. Only backfill
-- dates supported by the cycle start or unanimous, ordered order dates.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_attribute
        WHERE attrelid = 'cycle_days'::regclass AND attname = 'operational_date' AND NOT attisdropped
    ) THEN
        ALTER TABLE cycle_days ADD COLUMN operational_date date;

        UPDATE cycle_days d SET operational_date = c.started_at
        FROM cycles c
        WHERE c.id = d.cycle_id AND d.day = 1
          AND NOT EXISTS (
              SELECT 1 FROM orders o
              WHERE o.cycle_id = c.id AND o.recorded_on < c.started_at
          )
          AND NOT EXISTS (
              SELECT 1 FROM orders o
              WHERE o.cycle_id = c.id AND o.day = 1 AND o.recorded_on <> c.started_at
          );

        FOR n IN 2..3 LOOP
            UPDATE cycle_days d SET operational_date = evidence.recorded_on
            FROM cycle_days prev, (
                SELECT cycle_id, min(recorded_on) AS recorded_on
                FROM orders WHERE day = n
                GROUP BY cycle_id HAVING min(recorded_on) = max(recorded_on)
            ) evidence
            WHERE d.day = n AND d.completed_at IS NOT NULL
              AND prev.cycle_id = d.cycle_id AND prev.day = n - 1
              AND evidence.cycle_id = d.cycle_id
              AND evidence.recorded_on >= prev.operational_date;
        END LOOP;
    END IF;
END $$;
