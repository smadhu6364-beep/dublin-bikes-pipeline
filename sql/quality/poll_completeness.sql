-- severity: error
-- Each month must have at least {min_poll_completeness} of the expected 48 polls per station-day,
-- counted over the days actually covered by that month's file. Returns months below target.
WITH per_month AS (
    SELECT source_month,
           count(*) AS polls,
           count(DISTINCT station_id) * count(DISTINCT CAST(polled_at AS DATE)) * 48 AS expected_polls
    FROM stg_snapshots GROUP BY source_month
)
SELECT source_month, polls, expected_polls, round(polls / expected_polls, 4) AS completeness
FROM per_month
WHERE polls / expected_polls < {min_poll_completeness}
