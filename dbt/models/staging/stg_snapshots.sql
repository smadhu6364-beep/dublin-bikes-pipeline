-- dbt version of sql/staging/01_stg_snapshots.sql (same logic).
SELECT
    CAST("STATION ID" AS INTEGER)              AS station_id,
    CAST("TIME" AS TIMESTAMP)                  AS polled_at,
    CAST("LAST UPDATED" AS TIMESTAMP)          AS station_updated_at,
    "NAME"                                     AS station_name,
    CAST(BIKE_STANDS AS INTEGER)               AS bike_stands,
    CAST(AVAILABLE_BIKE_STANDS AS INTEGER)     AS free_stands,
    CAST(AVAILABLE_BIKES AS INTEGER)           AS bikes,
    STATUS                                     AS status,
    CAST(LATITUDE AS DOUBLE)                   AS lat,
    CAST(LONGITUDE AS DOUBLE)                  AS lon,
    "NAME" ILIKE '%TEST TERMINAL%'             AS is_test_station,
    month                                      AS source_month,
    _source_file                               AS source_file
FROM read_parquet('{{ var("raw_glob") }}', hive_partitioning = true)
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY CAST("STATION ID" AS INTEGER), CAST("TIME" AS TIMESTAMP)
    ORDER BY _ingested_at DESC) = 1
