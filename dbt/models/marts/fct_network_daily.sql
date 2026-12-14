-- dbt version of sql/marts/03_fct_network_daily.sql (same logic).
-- One row per day for the whole network: the service-level numbers a manager would track.
SELECT day,
       count(DISTINCT station_id)                              AS stations,
       sum(polls)                                              AS polls,
       sum(movements)                                          AS movements,
       round(100.0 * sum(empty_polls)   / nullif(sum(open_polls), 0), 2) AS pct_open_polls_empty,
       round(100.0 * sum(full_polls)    / nullif(sum(open_polls), 0), 2) AS pct_open_polls_full,
       round(100.0 * sum(healthy_polls) / nullif(sum(polls), 0), 2)      AS pct_all_polls_healthy
FROM {{ ref('fct_station_daily') }}
GROUP BY day
