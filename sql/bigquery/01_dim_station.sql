-- BigQuery version of sql/marts/01_dim_station.sql  (UNTESTED on BigQuery - see README)
-- arg_max -> ANY_VALUE(... HAVING MAX ...), bool_or -> LOGICAL_OR.
-- polled_at is DATETIME here: DuckDB writes naive timestamps to Parquet, which BigQuery loads as DATETIME.
CREATE OR REPLACE TABLE `{project}.{dataset}.dim_station` AS
SELECT station_id,
       ANY_VALUE(station_name HAVING MAX polled_at) AS station_name,
       ANY_VALUE(bike_stands  HAVING MAX polled_at) AS bike_stands,
       ANY_VALUE(lat          HAVING MAX polled_at) AS lat,
       ANY_VALUE(lon          HAVING MAX polled_at) AS lon,
       LOGICAL_OR(is_test_station)                  AS is_test_station,
       MIN(polled_at)                               AS first_seen,
       MAX(polled_at)                               AS last_seen
FROM `{project}.{dataset}.stg_snapshots`
GROUP BY station_id;
