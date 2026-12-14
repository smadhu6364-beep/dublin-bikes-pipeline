-- severity: error
-- Reconciliation: polls in fct_station_daily equal non-test polls in staging (nothing lost in the mart).
SELECT s.n AS staging_polls, m.n AS mart_polls
FROM (SELECT count(*) AS n FROM stg_snapshots WHERE NOT is_test_station) s,
     (SELECT sum(polls) AS n FROM fct_station_daily) m
WHERE s.n <> m.n
