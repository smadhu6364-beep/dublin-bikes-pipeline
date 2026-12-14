-- severity: error
-- Source freshness: the newest poll must be within {freshness_max_lag_hours} h of {expect_through}.
-- Skipped (no rows) unless --expect-through is passed; the archive is historical, so there is
-- no honest "now" to compare against by default.
SELECT max(polled_at) AS latest_poll, TIMESTAMP '{expect_through}' AS expected
FROM stg_snapshots
WHERE '{expect_through}' <> ''
HAVING max(polled_at) < TIMESTAMP '{expect_through}' - INTERVAL ({freshness_max_lag_hours}) HOUR
