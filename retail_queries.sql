-- name: customers
WITH customer_metrics AS (
    SELECT customer_id,
           SUM(quantity * price) AS total_spend,
           COUNT(DISTINCT invoice) AS order_count,
           MAX(invoice_date) AS last_purchase_date
    FROM retail_transactions
    GROUP BY customer_id
), ranked AS (
    SELECT *,
           NTILE(3) OVER (ORDER BY total_spend DESC, customer_id) AS spend_tier
    FROM customer_metrics
)
SELECT customer_id,
       total_spend,
       order_count,
       last_purchase_date,
       CASE spend_tier
           WHEN 1 THEN 'High'
           WHEN 2 THEN 'Medium'
           ELSE 'Low'
       END AS segment
FROM ranked
ORDER BY total_spend DESC, customer_id;

-- name: segments
WITH customer_metrics AS (
    SELECT customer_id, SUM(quantity * price) AS total_spend
    FROM retail_transactions
    GROUP BY customer_id
), ranked AS (
    SELECT *,
           NTILE(3) OVER (ORDER BY total_spend DESC, customer_id) AS spend_tier
    FROM customer_metrics
)
SELECT CASE spend_tier
           WHEN 1 THEN 'High'
           WHEN 2 THEN 'Medium'
           ELSE 'Low'
       END AS segment,
       COUNT(*) AS customers,
       SUM(total_spend) AS revenue_gbp,
       ROUND(
           100.0 * SUM(total_spend) / (SELECT SUM(total_spend) FROM ranked),
           2
       ) AS revenue_share_pct
FROM ranked
GROUP BY spend_tier
ORDER BY spend_tier;

-- name: monthly_revenue
SELECT strftime('%Y-%m', invoice_date) AS month,
       SUM(quantity * price) AS revenue_gbp
FROM retail_transactions
GROUP BY month
ORDER BY month;
