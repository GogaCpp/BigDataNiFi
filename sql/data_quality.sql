-- Data Quality & Completeness Verification Script for Lab 5 (BigDataNiFi)

-- 1. Total loaded rows (expected: 10000)
SELECT
    COUNT(*)                   AS total_rows,
    COUNT(DISTINCT record_id)  AS unique_record_ids,
    MIN(sale_date)             AS min_sale_date,
    MAX(sale_date)             AS max_sale_date,
    MIN(ingested_at)           AS first_ingested_at,
    MAX(ingested_at)           AS last_ingested_at
FROM public.raw_sales;

-- 2. Null check across critical fields (expected: 0 nulls in required fields)
SELECT
    COUNT(*) FILTER (WHERE id IS NULL)               AS null_id,
    COUNT(*) FILTER (WHERE customer_email IS NULL)   AS null_customer_email,
    COUNT(*) FILTER (WHERE product_name IS NULL)     AS null_product_name,
    COUNT(*) FILTER (WHERE product_category IS NULL) AS null_product_category,
    COUNT(*) FILTER (WHERE sale_date IS NULL)        AS null_sale_date,
    COUNT(*) FILTER (WHERE sale_quantity IS NULL)    AS null_sale_quantity,
    COUNT(*) FILTER (WHERE sale_total_price IS NULL) AS null_sale_total_price,
    COUNT(*) FILTER (WHERE store_name IS NULL)       AS null_store_name,
    COUNT(*) FILTER (WHERE supplier_name IS NULL)    AS null_supplier_name,
    COUNT(*) FILTER (WHERE customer_postal_code IS NULL) AS null_customer_postal_code,
    COUNT(*) FILTER (WHERE seller_postal_code IS NULL)   AS null_seller_postal_code,
    COUNT(*) FILTER (WHERE store_state IS NULL)          AS null_store_state
FROM public.raw_sales;

-- 3. Numeric range sanity checks (expected: all 0)
SELECT
    COUNT(*) FILTER (WHERE product_price <= 0)                    AS invalid_product_price,
    COUNT(*) FILTER (WHERE sale_quantity <= 0)                    AS invalid_sale_quantity,
    COUNT(*) FILTER (WHERE sale_total_price <= 0)                 AS invalid_sale_total_price,
    COUNT(*) FILTER (WHERE product_rating < 1 OR product_rating > 5) AS invalid_product_rating,
    COUNT(*) FILTER (WHERE product_reviews < 0)                   AS invalid_product_reviews,
    COUNT(*) FILTER (WHERE customer_age < 0 OR customer_age > 120) AS invalid_customer_age
FROM public.raw_sales;

-- 4. Row counts for all analytical mart views
SELECT 'vw_mart_products_top10'              AS view_name, COUNT(*) AS row_count FROM public.vw_mart_products_top10
UNION ALL SELECT 'vw_mart_products_revenue_by_category', COUNT(*) FROM public.vw_mart_products_revenue_by_category
UNION ALL SELECT 'vw_mart_products_rating_reviews',      COUNT(*) FROM public.vw_mart_products_rating_reviews
UNION ALL SELECT 'vw_mart_customers_top10',              COUNT(*) FROM public.vw_mart_customers_top10
UNION ALL SELECT 'vw_mart_customers_by_country',         COUNT(*) FROM public.vw_mart_customers_by_country
UNION ALL SELECT 'vw_mart_customers_avg_check',          COUNT(*) FROM public.vw_mart_customers_avg_check
UNION ALL SELECT 'vw_mart_time_monthly_yearly_trends',   COUNT(*) FROM public.vw_mart_time_monthly_yearly_trends
UNION ALL SELECT 'vw_mart_time_period_comparison',       COUNT(*) FROM public.vw_mart_time_period_comparison
UNION ALL SELECT 'vw_mart_time_quarterly_comparison',    COUNT(*) FROM public.vw_mart_time_quarterly_comparison
UNION ALL SELECT 'vw_mart_time_avg_order_by_month',      COUNT(*) FROM public.vw_mart_time_avg_order_by_month
UNION ALL SELECT 'vw_mart_stores_top5',                  COUNT(*) FROM public.vw_mart_stores_top5
UNION ALL SELECT 'vw_mart_stores_by_location',           COUNT(*) FROM public.vw_mart_stores_by_location
UNION ALL SELECT 'vw_mart_stores_avg_check',             COUNT(*) FROM public.vw_mart_stores_avg_check
UNION ALL SELECT 'vw_mart_suppliers_top5',               COUNT(*) FROM public.vw_mart_suppliers_top5
UNION ALL SELECT 'vw_mart_suppliers_avg_price',          COUNT(*) FROM public.vw_mart_suppliers_avg_price
UNION ALL SELECT 'vw_mart_suppliers_by_country',         COUNT(*) FROM public.vw_mart_suppliers_by_country
UNION ALL SELECT 'vw_mart_quality_top_bottom_rated',     COUNT(*) FROM public.vw_mart_quality_top_bottom_rated
UNION ALL SELECT 'vw_mart_quality_rating_sales_corr',    COUNT(*) FROM public.vw_mart_quality_rating_sales_corr
UNION ALL SELECT 'vw_mart_quality_rating_buckets',       COUNT(*) FROM public.vw_mart_quality_rating_buckets
UNION ALL SELECT 'vw_mart_quality_most_reviewed',        COUNT(*) FROM public.vw_mart_quality_most_reviewed
ORDER BY view_name;
