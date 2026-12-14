-- Location loyalty: only days inside November count, including partial weeks.
WITH weekly AS (
    SELECT member, site, date(day, '-6 days', 'weekday 1') AS monday,
           COUNT(*) AS visits, SUM(theo) AS theo, SUM(actual) AS actual
    FROM player_days WHERE day >= '2025-11-01' AND day < '2025-12-01'
    GROUP BY member, site, monday
), monthly AS (
    SELECT member, site, MAX(visits) AS max_visits_in_one_week,
           MAX(visits) > 1 AS repeat_in_week, SUM(visits) AS visits,
           SUM(theo) AS theo, SUM(actual) AS actual
    FROM weekly GROUP BY member, site
)
SELECT member, site, max_visits_in_one_week, repeat_in_week, visits,
       ROUND(theo / 100.0, 2) AS monthly_theo,
       ROUND(actual / 100.0, 2) AS monthly_actual,
       ROUND(theo / (100.0 * visits), 2) AS theo_per_visit,
       DENSE_RANK() OVER (PARTITION BY site ORDER BY theo DESC) AS site_rank
FROM monthly ORDER BY site, site_rank, member;
