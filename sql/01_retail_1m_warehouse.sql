-- ============================================================================
-- Enterprise 1M+ Row UK Retail Data Science Warehouse (SQLite Star Schema)
-- Source: Official UCI Online Retail II Multi-Sheet Excel (1,067,371 rows)
--   Sheet 1: 'Year 2009-2010' (525,461 rows)
--   Sheet 2: 'Year 2010-2011' (541,910 rows)
-- Author: Mostafa Saad
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_raw_invoice ON raw_retail_transactions(invoice);
CREATE INDEX IF NOT EXISTS idx_raw_cust ON raw_retail_transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_raw_sku ON raw_retail_transactions(stock_code);
CREATE INDEX IF NOT EXISTS idx_raw_ts ON raw_retail_transactions(invoice_ts);

-- 1. Complete 1.067M-Row Data Quality & Multi-Sheet Lineage Audit
DROP VIEW IF EXISTS v_million_row_qa_audit;
CREATE VIEW v_million_row_qa_audit AS
SELECT
    COUNT(*) AS total_raw_rows,
    SUM(CASE WHEN excel_sheet = 'Year 2009-2010' THEN 1 ELSE 0 END) AS sheet_2009_2010_rows,
    SUM(CASE WHEN excel_sheet = 'Year 2010-2011' THEN 1 ELSE 0 END) AS sheet_2010_2011_rows,
    SUM(CASE WHEN is_canceled = 1 THEN 1 ELSE 0 END) AS canceled_rows,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS missing_customer_id_rows,
    SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) AS non_positive_qty_rows,
    SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) AS non_positive_price_rows,
    SUM(CASE WHEN is_fee_code = 1 THEN 1 ELSE 0 END) AS non_product_fee_rows,
    SUM(CASE WHEN is_clean_sale = 1 THEN 1 ELSE 0 END) AS clean_identified_sales_rows,
    ROUND(SUM(CASE WHEN is_clean_sale = 1 THEN line_revenue_gbp ELSE 0.0 END), 2) AS clean_gross_revenue_gbp,
    ROUND(SUM(CASE WHEN is_canceled = 1 AND customer_id IS NOT NULL AND is_fee_code = 0 THEN ABS(line_revenue_gbp) ELSE 0.0 END), 2) AS canceled_value_gbp,
    COUNT(DISTINCT CASE WHEN is_clean_sale = 1 THEN customer_id END) AS distinct_customers,
    COUNT(DISTINCT CASE WHEN is_clean_sale = 1 THEN invoice END) AS distinct_clean_invoices,
    COUNT(DISTINCT CASE WHEN is_clean_sale = 1 THEN stock_code END) AS distinct_skus,
    COUNT(DISTINCT CASE WHEN is_clean_sale = 1 THEN country END) AS distinct_countries
FROM raw_retail_transactions;

-- 2. Clean Identified Customer Sales Fact View
DROP VIEW IF EXISTS fact_clean_sales;
CREATE VIEW fact_clean_sales AS
SELECT
    invoice,
    stock_code,
    description,
    quantity,
    unit_price,
    line_revenue_gbp,
    customer_id,
    country,
    CASE WHEN country = 'United Kingdom' THEN 1 ELSE 0 END AS is_uk,
    excel_sheet,
    invoice_ts,
    substr(invoice_ts, 1, 7) AS order_month,
    substr(invoice_ts, 1, 10) AS order_date,
    strftime('%Y-W%W', invoice_ts) AS order_week,
    CAST(strftime('%w', invoice_ts) AS INTEGER) AS order_dow,
    CAST(strftime('%H', invoice_ts) AS INTEGER) AS order_hour
FROM raw_retail_transactions
WHERE is_clean_sale = 1;

-- 3. Pre-Aggregated Invoice Grain Fact View (Guaranteed Zero Fan-Out)
DROP VIEW IF EXISTS fact_invoices_agg;
CREATE VIEW fact_invoices_agg AS
SELECT
    invoice,
    MIN(customer_id) AS customer_id,
    MIN(country) AS country,
    MIN(is_uk) AS is_uk,
    MIN(excel_sheet) AS excel_sheet,
    MIN(invoice_ts) AS invoice_ts,
    MIN(order_month) AS order_month,
    MIN(order_date) AS order_date,
    MIN(order_week) AS order_week,
    COUNT(*) AS line_items,
    COUNT(DISTINCT stock_code) AS distinct_skus,
    SUM(quantity) AS total_units,
    ROUND(SUM(line_revenue_gbp), 2) AS invoice_revenue_gbp,
    ROUND(AVG(unit_price), 2) AS avg_unit_price_gbp
FROM fact_clean_sales
GROUP BY invoice;

-- 4. Preserved Customer Cancellation & Return Behavior Audit (Never Throw Away Cancellations!)
DROP VIEW IF EXISTS v_customer_cancellation_behavior;
CREATE VIEW v_customer_cancellation_behavior AS
SELECT
    customer_id,
    COUNT(DISTINCT CASE WHEN is_canceled = 1 THEN invoice END) AS canceled_invoices,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN ABS(line_revenue_gbp) ELSE 0.0 END), 2) AS canceled_gbp,
    SUM(CASE WHEN is_canceled = 1 THEN ABS(quantity) ELSE 0 END) AS canceled_units
FROM raw_retail_transactions
WHERE customer_id IS NOT NULL
  AND is_fee_code = 0
GROUP BY customer_id;

-- 5. Monthly Executive KPIs with Window Functions (MoM, YoY & 3M Rolling Revenue)
DROP VIEW IF EXISTS v_monthly_executive_kpis;
CREATE VIEW v_monthly_executive_kpis AS
WITH m AS (
    SELECT
        order_month,
        COUNT(*) AS invoices,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(total_units) AS total_units,
        ROUND(SUM(invoice_revenue_gbp), 2) AS revenue_gbp,
        ROUND(AVG(invoice_revenue_gbp), 2) AS avg_order_value_gbp,
        ROUND(100.0 * SUM(CASE WHEN is_uk = 0 THEN invoice_revenue_gbp ELSE 0.0 END) / NULLIF(SUM(invoice_revenue_gbp), 0), 2) AS intl_rev_share_pct
    FROM fact_invoices_agg
    GROUP BY order_month
)
SELECT
    m.*,
    ROUND(100.0 * (m.revenue_gbp - LAG(m.revenue_gbp, 1) OVER (ORDER BY m.order_month)) / NULLIF(LAG(m.revenue_gbp, 1) OVER (ORDER BY m.order_month), 0), 2) AS mom_growth_pct,
    ROUND(100.0 * (m.revenue_gbp - LAG(m.revenue_gbp, 12) OVER (ORDER BY m.order_month)) / NULLIF(LAG(m.revenue_gbp, 12) OVER (ORDER BY m.order_month), 0), 2) AS yoy_growth_pct,
    ROUND(AVG(m.revenue_gbp) OVER (ORDER BY m.order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rev_3m_rolling_avg
FROM m
ORDER BY m.order_month;

-- 6. Country Revenue & Pareto Concentration Scorecard
DROP VIEW IF EXISTS v_country_performance;
CREATE VIEW v_country_performance AS
WITH c AS (
    SELECT
        country,
        COUNT(DISTINCT customer_id) AS customers,
        COUNT(*) AS invoices,
        SUM(total_units) AS total_units,
        ROUND(SUM(invoice_revenue_gbp), 2) AS revenue_gbp,
        ROUND(AVG(invoice_revenue_gbp), 2) AS avg_order_value_gbp
    FROM fact_invoices_agg
    GROUP BY country
)
SELECT
    c.*,
    ROUND(100.0 * c.revenue_gbp / SUM(c.revenue_gbp) OVER (), 2) AS rev_share_pct,
    ROUND(100.0 * SUM(c.revenue_gbp) OVER (ORDER BY c.revenue_gbp DESC ROWS UNBOUNDED PRECEDING) / SUM(c.revenue_gbp) OVER (), 2) AS cum_rev_share_pct
FROM c
ORDER BY c.revenue_gbp DESC;

-- 7. SKU ABC Pareto Classification across 4,600+ Real Products
DROP VIEW IF EXISTS v_product_abc_pareto;
CREATE VIEW v_product_abc_pareto AS
WITH p AS (
    SELECT
        stock_code,
        MAX(description) AS product_name,
        COUNT(DISTINCT invoice) AS orders,
        COUNT(DISTINCT customer_id) AS unique_buyers,
        SUM(quantity) AS total_units,
        ROUND(AVG(unit_price), 2) AS avg_price_gbp,
        ROUND(SUM(line_revenue_gbp), 2) AS revenue_gbp
    FROM fact_clean_sales
    GROUP BY stock_code
),
ranked AS (
    SELECT
        p.*,
        ROUND(100.0 * p.revenue_gbp / SUM(p.revenue_gbp) OVER (), 4) AS rev_share_pct,
        ROUND(100.0 * SUM(p.revenue_gbp) OVER (ORDER BY p.revenue_gbp DESC ROWS UNBOUNDED PRECEDING) / SUM(p.revenue_gbp) OVER (), 2) AS cum_rev_share_pct
    FROM p
)
SELECT
    r.*,
    CASE
        WHEN r.cum_rev_share_pct <= 70.0 THEN 'A (Core 70%)'
        WHEN r.cum_rev_share_pct <= 90.0 THEN 'B (Growth 20%)'
        ELSE 'C (Long Tail 10%)'
    END AS abc_class
FROM ranked r
ORDER BY r.revenue_gbp DESC;

-- 8. Customer First-Purchase Cohort & Retention Base
DROP VIEW IF EXISTS v_cohort_retention_base;
CREATE VIEW v_cohort_retention_base AS
WITH first_order AS (
    SELECT
        customer_id,
        MIN(order_month) AS cohort_month,
        MIN(invoice_ts) AS first_ts,
        MAX(invoice_ts) AS last_ts,
        COUNT(*) AS lifetime_orders,
        ROUND(SUM(invoice_revenue_gbp), 2) AS lifetime_revenue_gbp,
        MIN(is_uk) AS is_uk
    FROM fact_invoices_agg
    GROUP BY customer_id
)
SELECT
    f.customer_id,
    fo.cohort_month,
    f.order_month,
    ((CAST(substr(f.order_month, 1, 4) AS INTEGER) - CAST(substr(fo.cohort_month, 1, 4) AS INTEGER)) * 12
      + (CAST(substr(f.order_month, 6, 2) AS INTEGER) - CAST(substr(fo.cohort_month, 6, 2) AS INTEGER))) AS cohort_index,
    f.invoice_revenue_gbp,
    fo.lifetime_orders,
    fo.lifetime_revenue_gbp,
    fo.is_uk
FROM fact_invoices_agg f
INNER JOIN first_order fo ON f.customer_id = fo.customer_id;

-- 9. Weekly Revenue Time-Series Base (For Walk-Forward Forecasting)
DROP VIEW IF EXISTS v_weekly_revenue_series;
CREATE VIEW v_weekly_revenue_series AS
SELECT
    order_week,
    MIN(order_date) AS week_start_date,
    COUNT(*) AS invoices,
    COUNT(DISTINCT customer_id) AS active_customers,
    SUM(total_units) AS total_units,
    ROUND(SUM(invoice_revenue_gbp), 2) AS revenue_gbp
FROM fact_invoices_agg
GROUP BY order_week
ORDER BY week_start_date;
