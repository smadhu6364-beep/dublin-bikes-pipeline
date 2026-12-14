-- severity: error
-- Grain check: one row per (station_id, polled_at) in staging.
SELECT station_id, polled_at, count(*) AS n
FROM stg_snapshots GROUP BY ALL HAVING count(*) > 1
