-- BigQuery version of sql/marts/03_fct_network_daily.sql  (UNTESTED on BigQuery - see README)
CREATE OR REPLACE TABLE `{project}.{dataset}.fct_network_daily` AS
SELECT day,
       COUNT(DISTINCT station_id)                                              AS stations,
       SUM(polls)                                                              AS polls,
       SUM(movements)                                                          AS movements,
       ROUND(100 * SAFE_DIVIDE(SUM(empty_polls),   SUM(open_polls)), 2)        AS pct_open_polls_empty,
       ROUND(100 * SAFE_DIVIDE(SUM(full_polls),    SUM(open_polls)), 2)        AS pct_open_polls_full,
       ROUND(100 * SAFE_DIVIDE(SUM(healthy_polls), SUM(polls)), 2)             AS pct_all_polls_healthy
FROM `{project}.{dataset}.fct_station_daily`
GROUP BY day;
