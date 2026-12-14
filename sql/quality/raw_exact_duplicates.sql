-- severity: warn
-- Exact duplicate rows in the raw layer (staging removes them, so this only warns).
SELECT "STATION ID", "TIME", count(*) AS n
FROM read_parquet('{raw_glob}', hive_partitioning = true)
GROUP BY "STATION ID", "TIME", "LAST UPDATED", "NAME", BIKE_STANDS, AVAILABLE_BIKE_STANDS,
         AVAILABLE_BIKES, STATUS, ADDRESS, LATITUDE, LONGITUDE
HAVING count(*) > 1
