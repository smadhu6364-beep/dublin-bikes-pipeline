-- BigQuery version of sql/marts/02_fct_station_daily.sql  (UNTESTED on BigQuery - see README)
-- FILTER (WHERE ...) -> COUNTIF / SUM(IF(...)); INTERVAL comparison -> DATETIME_DIFF.
CREATE OR REPLACE TABLE `{project}.{dataset}.fct_station_daily` AS
WITH ordered AS (
    SELECT station_id, polled_at, status, bikes, free_stands,
           LAG(bikes)     OVER w AS prev_bikes,
           LAG(polled_at) OVER w AS prev_polled_at,
           LAG(status)    OVER w AS prev_status
    FROM `{project}.{dataset}.stg_snapshots`
    WHERE NOT is_test_station
    WINDOW w AS (PARTITION BY station_id ORDER BY polled_at)
)
SELECT station_id,
       DATE(polled_at)                                                   AS day,
       COUNT(*)                                                          AS polls,
       COUNTIF(status = 'OPEN')                                          AS open_polls,
       COUNTIF(status = 'OPEN' AND bikes = 0)                            AS empty_polls,
       COUNTIF(status = 'OPEN' AND free_stands = 0)                      AS full_polls,
       COUNTIF(status = 'OPEN' AND bikes >= 3 AND free_stands >= 3)      AS healthy_polls,
       COALESCE(SUM(IF(prev_bikes IS NOT NULL
                       AND DATETIME_DIFF(polled_at, prev_polled_at, MINUTE) <= 35
                       AND status = 'OPEN' AND prev_status = 'OPEN',
                       ABS(bikes - prev_bikes), 0)), 0)                  AS movements
FROM ordered
GROUP BY station_id, day;
