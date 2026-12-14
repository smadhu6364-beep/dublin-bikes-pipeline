-- severity: error
-- Marts are not stale: the latest day in fct_network_daily equals the latest day in staging.
SELECT (SELECT max(CAST(polled_at AS DATE)) FROM stg_snapshots) AS staging_max_day,
       (SELECT max(day) FROM fct_network_daily)                 AS mart_max_day
WHERE staging_max_day IS DISTINCT FROM mart_max_day
