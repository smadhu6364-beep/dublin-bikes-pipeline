SELECT station_id, polled_at, count(*) AS n
FROM {{ ref('stg_snapshots') }} GROUP BY ALL HAVING count(*) > 1
