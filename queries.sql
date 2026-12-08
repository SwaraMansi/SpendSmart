-- name: segments
WITH filtered AS (
    SELECT * FROM businesses
    WHERE (? IS NULL OR industry = ?)
), ranked AS (
    SELECT *, NTILE(3) OVER (ORDER BY monthly_spend DESC) AS tier
    FROM filtered
)
SELECT CASE tier WHEN 1 THEN '1 High' WHEN 2 THEN '2 Medium' ELSE '3 Low' END AS segment,
       COUNT(*) AS businesses,
       ROUND(AVG(monthly_spend)) AS avg_spend,
       ROUND(100.0 * AVG(approved), 1) AS approval_pct,
       SUM(approved) AS approved
FROM ranked
GROUP BY tier
ORDER BY tier;

-- name: funnel
WITH filtered AS (
    SELECT * FROM businesses
    WHERE (? IS NULL OR industry = ?)
)
SELECT '1 Visited' AS stage, COALESCE(SUM(visited), 0) AS users FROM filtered
UNION ALL SELECT '2 Started', COALESCE(SUM(started), 0) FROM filtered
UNION ALL SELECT '3 Submitted', COALESCE(SUM(submitted), 0) FROM filtered
UNION ALL SELECT '4 Approved', COALESCE(SUM(approved), 0) FROM filtered;

-- name: ab_test
WITH filtered AS (
    SELECT * FROM businesses
    WHERE (? IS NULL OR industry = ?)
)
SELECT ab_group,
       SUM(started) AS started,
       SUM(submitted) AS submitted,
       CASE WHEN SUM(started) > 0
            THEN ROUND(100.0 * SUM(submitted) / SUM(started), 1)
       END AS submit_pct
FROM filtered
GROUP BY ab_group
ORDER BY ab_group;
