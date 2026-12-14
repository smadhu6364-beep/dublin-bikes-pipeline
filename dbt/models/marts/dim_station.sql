-- dbt version of sql/marts/01_dim_station.sql (same logic).
-- One row per station: latest name, capacity and location seen.
SELECT station_id,
       arg_max(station_name, polled_at)  AS station_name,
       arg_max(bike_stands, polled_at)   AS bike_stands,
       arg_max(lat, polled_at)           AS lat,
       arg_max(lon, polled_at)           AS lon,
       bool_or(is_test_station)          AS is_test_station,
       min(polled_at)                    AS first_seen,
       max(polled_at)                    AS last_seen
FROM {{ ref('stg_snapshots') }}
GROUP BY station_id
