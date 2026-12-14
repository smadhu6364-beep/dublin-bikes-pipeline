-- severity: error
-- Physical bound: bikes + free stands can never exceed the dock total (lower is allowed:
-- docks out of service). Also no negative counts.
SELECT * FROM stg_snapshots
WHERE bikes + free_stands > bike_stands OR bikes < 0 OR free_stands < 0
