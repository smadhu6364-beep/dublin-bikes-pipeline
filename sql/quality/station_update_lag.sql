-- severity: warn
-- Stations whose last self-report is over 1 h older than the poll in more than 5% of their polls.
SELECT station_id,
       round(avg(CASE WHEN polled_at - station_updated_at > INTERVAL 1 HOUR THEN 1 ELSE 0 END), 4) AS stale_share
FROM stg_snapshots GROUP BY station_id
HAVING stale_share > 0.05
