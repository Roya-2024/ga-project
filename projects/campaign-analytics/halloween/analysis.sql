-- Preaggregate activity so a voucher is counted once, even with multiple sites.
WITH cohort AS (
    SELECT member, MAX(redeemed IS NOT NULL) AS redeemed
    FROM offers WHERE issued = '2025-10-31' GROUP BY member
), outcomes AS (
    SELECT c.member, c.redeemed, COUNT(DISTINCT p.day) AS active_days,
           COALESCE(SUM(p.theo), 0) AS theo
    FROM cohort c LEFT JOIN player_days p ON p.member = c.member
      AND p.day BETWEEN '2025-11-02' AND '2025-11-08'
    GROUP BY c.member, c.redeemed
)
SELECT redeemed, COUNT(*) AS members,
       ROUND(100.0 * AVG(active_days > 0), 2) AS return_pct,
       ROUND(AVG(theo) / 100.0, 2) AS theo_per_member
FROM outcomes GROUP BY redeemed ORDER BY redeemed;
