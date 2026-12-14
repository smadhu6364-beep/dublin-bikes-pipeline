SELECT * FROM {{ ref('stg_snapshots') }}
WHERE bikes + free_stands > bike_stands OR bikes < 0 OR free_stands < 0
