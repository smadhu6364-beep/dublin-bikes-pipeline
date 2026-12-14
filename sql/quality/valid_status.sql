-- severity: error
-- Status must be one of the two published values.
SELECT status, count(*) AS n FROM stg_snapshots
WHERE status NOT IN ('OPEN', 'CLOSED') GROUP BY status
