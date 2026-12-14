-- dbt version of sql/marts/02_fct_station_daily.sql (same logic).
-- One row per customer station per day (test dock excluded).
-- movements = sum of |change in docked bikes| between consecutive polls <= 35 min apart, both OPEN.
-- This is a LOWER-BOUND proxy for rentals + returns, NOT a trip count (vans also move bikes).
WITH ordered AS (
    SELECT station_id, polled_at, status, bikes, free_stands,
           LAG(bikes)     OVER w AS prev_bikes,
           LAG(polled_at) OVER w AS prev_polled_at,
           LAG(status)    OVER w AS prev_status
    FROM {{ ref('stg_snapshots') }}
    WHERE NOT is_test_station
    WINDOW w AS (PARTITION BY station_id ORDER BY polled_at)
)
SELECT station_id,
       CAST(polled_at AS DATE)                                             AS day,
       count(*)                                                            AS polls,
       count(*) FILTER (WHERE status = 'OPEN')                             AS open_polls,
       count(*) FILTER (WHERE status = 'OPEN' AND bikes = 0)               AS empty_polls,
       count(*) FILTER (WHERE status = 'OPEN' AND free_stands = 0)         AS full_polls,
       count(*) FILTER (WHERE status = 'OPEN' AND bikes >= 3 AND free_stands >= 3) AS healthy_polls,
       coalesce(sum(abs(bikes - prev_bikes)) FILTER (
           WHERE prev_bikes IS NOT NULL
             AND polled_at - prev_polled_at <= INTERVAL 35 MINUTE
             AND status = 'OPEN' AND prev_status = 'OPEN'), 0)            AS movements
FROM ordered
GROUP BY ALL
