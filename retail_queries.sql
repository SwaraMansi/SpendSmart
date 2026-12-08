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

-- name: monthly_revenue_by_year
SELECT CAST(strftime('%Y', invoice_date) AS INTEGER) AS year,
       CAST(strftime('%m', invoice_date) AS INTEGER) AS month_number,
       SUM(quantity * price) AS revenue_gbp
FROM retail_transactions
GROUP BY year, month_number
ORDER BY year, month_number;

-- name: cohort_retention
WITH first_purchase AS (
    SELECT customer_id,
           date(MIN(invoice_date), 'start of month') AS cohort_month
    FROM retail_transactions
    GROUP BY customer_id
), monthly_activity AS (
    SELECT customer_id,
           date(invoice_date, 'start of month') AS activity_month
    FROM retail_transactions
    GROUP BY customer_id, activity_month
), cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_customers
    FROM first_purchase
    GROUP BY cohort_month
), all_months AS (
    SELECT DISTINCT activity_month
    FROM monthly_activity
), cohort_periods AS (
    SELECT cohort_sizes.cohort_month,
           cohort_sizes.cohort_customers,
           all_months.activity_month,
           (
               (CAST(strftime('%Y', all_months.activity_month) AS INTEGER)
                - CAST(strftime('%Y', cohort_sizes.cohort_month) AS INTEGER)) * 12
               + CAST(strftime('%m', all_months.activity_month) AS INTEGER)
               - CAST(strftime('%m', cohort_sizes.cohort_month) AS INTEGER)
           ) AS month_number
    FROM cohort_sizes
    JOIN all_months
      ON all_months.activity_month >= cohort_sizes.cohort_month
), active_customers AS (
    SELECT first_purchase.cohort_month,
           monthly_activity.activity_month,
           COUNT(*) AS active_customers
    FROM first_purchase
    JOIN monthly_activity
      ON monthly_activity.customer_id = first_purchase.customer_id
    GROUP BY first_purchase.cohort_month, monthly_activity.activity_month
)
SELECT cohort_periods.cohort_month,
       cohort_periods.month_number,
       COALESCE(active_customers.active_customers, 0) AS active_customers,
       cohort_periods.cohort_customers,
       ROUND(
           100.0 * COALESCE(active_customers.active_customers, 0)
           / cohort_periods.cohort_customers,
           1
       ) AS retention_pct
FROM cohort_periods
LEFT JOIN active_customers
  ON active_customers.cohort_month = cohort_periods.cohort_month
 AND active_customers.activity_month = cohort_periods.activity_month
ORDER BY cohort_periods.cohort_month, cohort_periods.month_number;
