SELECT 1 FROM
  (SELECT count(*) AS n FROM {{ ref('stg_snapshots') }} WHERE NOT is_test_station) s,
  (SELECT sum(polls) AS n FROM {{ ref('fct_station_daily') }}) m
WHERE s.n <> m.n
