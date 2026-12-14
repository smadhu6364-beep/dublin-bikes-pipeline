-- severity: error
-- Every expected staging column exists with the expected type. Returns missing/mistyped columns.
WITH expected(column_name, data_type) AS (VALUES
    ('station_id','INTEGER'), ('polled_at','TIMESTAMP'), ('station_updated_at','TIMESTAMP'),
    ('station_name','VARCHAR'), ('bike_stands','INTEGER'), ('free_stands','INTEGER'),
    ('bikes','INTEGER'), ('status','VARCHAR'), ('lat','DOUBLE'), ('lon','DOUBLE'))
SELECT e.column_name, e.data_type, c.data_type AS actual_type
FROM expected e
LEFT JOIN information_schema.columns c
  ON c.table_name = 'stg_snapshots' AND c.column_name = e.column_name
WHERE c.data_type IS DISTINCT FROM e.data_type
