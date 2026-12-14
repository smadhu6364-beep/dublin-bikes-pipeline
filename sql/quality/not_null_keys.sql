-- severity: error
-- Key and measure columns must never be NULL (a NULL means a failed cast or a blank field).
SELECT * FROM stg_snapshots
WHERE station_id IS NULL OR polled_at IS NULL OR bikes IS NULL
   OR free_stands IS NULL OR bike_stands IS NULL OR status IS NULL
