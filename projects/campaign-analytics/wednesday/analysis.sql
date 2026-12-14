-- Compare Wednesdays against other November days, including days with no activity.
WITH RECURSIVE calendar(day) AS (
    SELECT '2025-11-01'
    UNION ALL SELECT date(day, '+1 day') FROM calendar WHERE day < '2025-11-30'
), daily AS (
    SELECT c.day, COUNT(DISTINCT p.member) AS players, COALESCE(SUM(p.theo), 0) AS theo
    FROM calendar c LEFT JOIN player_days p ON p.day = c.day
    GROUP BY c.day
)
SELECT CASE WHEN strftime('%w', day) = '3' THEN 'Wednesday' ELSE 'Other days' END AS segment,
       COUNT(*) AS days, ROUND(AVG(players), 2) AS players_per_day,
       ROUND(AVG(theo) / 100.0, 2) AS theo_per_day
FROM daily GROUP BY segment ORDER BY segment;
