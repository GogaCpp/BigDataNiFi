-- Analytical SQL Data Marts (Views) for Lab 5 (BigDataNiFi)
-- Covers all 6 marts and all 18 required analytical reports.

-- ============================================================================
-- 1. Витрина продаж по продуктам
-- ============================================================================

-- 1.1 Топ-10 самых продаваемых продуктов
CREATE OR REPLACE VIEW public.vw_mart_products_top10 AS
SELECT
    product_name,
    product_brand,
    product_category,
    product_name || ' — ' || product_brand || ' (' || product_category || ')' AS product_label,
    SUM(sale_quantity)                         AS total_quantity_sold,
    ROUND(SUM(sale_total_price), 2)            AS total_revenue,
    COUNT(*)                                   AS sales_count
FROM public.raw_sales
GROUP BY product_name, product_brand, product_category
ORDER BY total_quantity_sold DESC, total_revenue DESC
LIMIT 10;

-- 1.2 Общая выручка по категориям продуктов
CREATE OR REPLACE VIEW public.vw_mart_products_revenue_by_category AS
SELECT
    product_category,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    SUM(sale_quantity)              AS total_quantity_sold,
    COUNT(*)                        AS sales_count,
    ROUND(
        SUM(sale_total_price) * 100.0 / NULLIF(SUM(SUM(sale_total_price)) OVER (), 0),
        2
    ) AS revenue_share_pct
FROM public.raw_sales
GROUP BY product_category
ORDER BY total_revenue DESC;

-- 1.3 Средний рейтинг и количество отзывов для каждого продукта
CREATE OR REPLACE VIEW public.vw_mart_products_rating_reviews AS
SELECT
    product_name,
    product_brand,
    product_category,
    product_name || ' — ' || product_brand || ' (' || product_category || ')' AS product_label,
    ROUND(AVG(product_rating), 2)   AS avg_rating,
    SUM(product_reviews)            AS total_reviews,
    ROUND(AVG(product_reviews), 1)  AS avg_reviews_per_sale,
    COUNT(*)                        AS sales_count
FROM public.raw_sales
GROUP BY product_name, product_brand, product_category
ORDER BY avg_rating DESC, total_reviews DESC;


-- ============================================================================
-- 2. Витрина продаж по клиентам
-- ============================================================================

-- 2.1 Топ-10 клиентов с наибольшей общей суммой покупок
CREATE OR REPLACE VIEW public.vw_mart_customers_top10 AS
SELECT
    customer_email,
    customer_first_name || ' ' || customer_last_name AS customer_name,
    customer_country,
    ROUND(SUM(sale_total_price), 2) AS total_spent,
    COUNT(*)                        AS orders_count,
    ROUND(AVG(sale_total_price), 2) AS avg_check
FROM public.raw_sales
GROUP BY customer_email, customer_first_name, customer_last_name, customer_country
ORDER BY total_spent DESC
LIMIT 10;

-- 2.2 Распределение клиентов по странам
CREATE OR REPLACE VIEW public.vw_mart_customers_by_country AS
SELECT
    customer_country,
    COUNT(DISTINCT customer_email)  AS customers_count,
    COUNT(*)                        AS orders_count,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    ROUND(AVG(sale_total_price), 2) AS avg_check
FROM public.raw_sales
GROUP BY customer_country
ORDER BY customers_count DESC, total_revenue DESC;

-- 2.3 Средний чек для каждого клиента
CREATE OR REPLACE VIEW public.vw_mart_customers_avg_check AS
SELECT
    customer_email,
    customer_first_name || ' ' || customer_last_name AS customer_name,
    customer_country,
    COUNT(*)                        AS orders_count,
    ROUND(SUM(sale_total_price), 2) AS total_spent,
    ROUND(AVG(sale_total_price), 2) AS avg_check
FROM public.raw_sales
GROUP BY customer_email, customer_first_name, customer_last_name, customer_country
ORDER BY avg_check DESC, total_spent DESC;


-- ============================================================================
-- 3. Витрина продаж по времени
-- ============================================================================

-- 3.1 Месячные и годовые тренды продаж
CREATE OR REPLACE VIEW public.vw_mart_time_monthly_yearly_trends AS
WITH monthly AS (
    SELECT
        EXTRACT(YEAR FROM sale_date)::INTEGER          AS sale_year,
        EXTRACT(MONTH FROM sale_date)::INTEGER         AS sale_month,
        DATE_TRUNC('month', sale_date)::DATE           AS period_start,
        TO_CHAR(DATE_TRUNC('month', sale_date), 'YYYY-MM') AS year_month,
        COUNT(*)                                       AS orders_count,
        SUM(sale_quantity)                             AS total_quantity,
        ROUND(SUM(sale_total_price), 2)                AS total_revenue,
        ROUND(AVG(sale_total_price), 2)                AS avg_order_value
    FROM public.raw_sales
    GROUP BY 1, 2, 3, 4
)
SELECT
    sale_year,
    sale_month,
    period_start,
    year_month,
    orders_count,
    total_quantity,
    total_revenue,
    avg_order_value,
    ROUND(SUM(total_revenue) OVER (PARTITION BY sale_year), 2) AS yearly_total_revenue,
    ROUND(SUM(total_revenue) OVER (PARTITION BY sale_year ORDER BY period_start), 2) AS cumulative_revenue
FROM monthly
ORDER BY period_start;

-- 3.2 Сравнение выручки за разные периоды (месяц к месяцу)
CREATE OR REPLACE VIEW public.vw_mart_time_period_comparison AS
WITH monthly AS (
    SELECT
        EXTRACT(YEAR FROM sale_date)::INTEGER  AS sale_year,
        EXTRACT(MONTH FROM sale_date)::INTEGER AS sale_month,
        DATE_TRUNC('month', sale_date)::DATE   AS period_start,
        TO_CHAR(DATE_TRUNC('month', sale_date), 'YYYY-MM') AS year_month,
        COUNT(*)                               AS orders_count,
        ROUND(SUM(sale_total_price), 2)        AS total_revenue
    FROM public.raw_sales
    GROUP BY 1, 2, 3, 4
)
SELECT
    sale_year,
    sale_month,
    period_start,
    year_month,
    orders_count,
    total_revenue,
    LAG(total_revenue) OVER (ORDER BY period_start) AS prev_month_revenue,
    ROUND(
        total_revenue - LAG(total_revenue) OVER (ORDER BY period_start),
        2
    ) AS mom_diff,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY period_start)) * 100.0
        / NULLIF(LAG(total_revenue) OVER (ORDER BY period_start), 0),
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY period_start;

-- 3.2b Сравнение выручки по кварталам
CREATE OR REPLACE VIEW public.vw_mart_time_quarterly_comparison AS
WITH quarterly AS (
    SELECT
        EXTRACT(YEAR FROM sale_date)::INTEGER    AS sale_year,
        EXTRACT(QUARTER FROM sale_date)::INTEGER AS sale_quarter,
        EXTRACT(YEAR FROM sale_date)::TEXT || '-Q' || EXTRACT(QUARTER FROM sale_date)::TEXT AS quarter_label,
        COUNT(*)                                 AS orders_count,
        SUM(sale_quantity)                       AS total_quantity,
        ROUND(SUM(sale_total_price), 2)          AS total_revenue
    FROM public.raw_sales
    GROUP BY 1, 2, 3
)
SELECT
    sale_year,
    sale_quarter,
    quarter_label,
    orders_count,
    total_quantity,
    total_revenue,
    LAG(total_revenue) OVER (ORDER BY sale_year, sale_quarter) AS prev_quarter_revenue,
    ROUND(
        total_revenue - LAG(total_revenue) OVER (ORDER BY sale_year, sale_quarter),
        2
    ) AS qoq_diff,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY sale_year, sale_quarter)) * 100.0
        / NULLIF(LAG(total_revenue) OVER (ORDER BY sale_year, sale_quarter), 0),
        2
    ) AS qoq_growth_pct
FROM quarterly
ORDER BY sale_year, sale_quarter;

-- 3.3 Средний размер заказа по месяцам
CREATE OR REPLACE VIEW public.vw_mart_time_avg_order_by_month AS
SELECT
    EXTRACT(YEAR FROM sale_date)::INTEGER  AS sale_year,
    EXTRACT(MONTH FROM sale_date)::INTEGER AS sale_month,
    DATE_TRUNC('month', sale_date)::DATE   AS period_start,
    TO_CHAR(DATE_TRUNC('month', sale_date), 'YYYY-MM') AS year_month,
    COUNT(*)                               AS orders_count,
    ROUND(AVG(sale_total_price), 2)        AS avg_order_revenue,
    ROUND(AVG(sale_quantity), 2)           AS avg_order_quantity
FROM public.raw_sales
GROUP BY 1, 2, 3, 4
ORDER BY period_start;


-- ============================================================================
-- 4. Витрина продаж по магазинам
-- ============================================================================

-- 4.1 Топ-5 магазинов с наибольшей выручкой
CREATE OR REPLACE VIEW public.vw_mart_stores_top5 AS
SELECT
    store_name,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    COUNT(*)                        AS orders_count,
    SUM(sale_quantity)              AS total_quantity,
    ROUND(AVG(sale_total_price), 2) AS avg_check
FROM public.raw_sales
GROUP BY store_name
ORDER BY total_revenue DESC
LIMIT 5;

-- 4.2 Распределение продаж по городам и странам
CREATE OR REPLACE VIEW public.vw_mart_stores_by_location AS
SELECT
    store_country,
    store_city,
    COUNT(DISTINCT store_name)      AS stores_count,
    COUNT(*)                        AS orders_count,
    SUM(sale_quantity)              AS total_quantity,
    ROUND(SUM(sale_total_price), 2) AS total_revenue
FROM public.raw_sales
GROUP BY store_country, store_city
ORDER BY total_revenue DESC, orders_count DESC;

-- 4.3 Средний чек для каждого магазина
CREATE OR REPLACE VIEW public.vw_mart_stores_avg_check AS
SELECT
    store_name,
    COUNT(*)                        AS orders_count,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    ROUND(AVG(sale_total_price), 2) AS avg_check
FROM public.raw_sales
GROUP BY store_name
ORDER BY avg_check DESC, total_revenue DESC;


-- ============================================================================
-- 5. Витрина продаж по поставщикам
-- ============================================================================

-- 5.1 Топ-5 поставщиков с наибольшей выручкой
CREATE OR REPLACE VIEW public.vw_mart_suppliers_top5 AS
SELECT
    supplier_name,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    COUNT(*)                        AS orders_count,
    SUM(sale_quantity)              AS total_quantity,
    ROUND(AVG(product_price), 2)    AS avg_product_price
FROM public.raw_sales
GROUP BY supplier_name
ORDER BY total_revenue DESC
LIMIT 5;

-- 5.2 Средняя цена товаров от каждого поставщика
CREATE OR REPLACE VIEW public.vw_mart_suppliers_avg_price AS
SELECT
    supplier_name,
    ROUND(AVG(product_price), 2)    AS avg_product_price,
    ROUND(MIN(product_price), 2)    AS min_product_price,
    ROUND(MAX(product_price), 2)    AS max_product_price,
    COUNT(*)                        AS sales_count
FROM public.raw_sales
GROUP BY supplier_name
ORDER BY avg_product_price DESC;

-- 5.3 Распределение продаж по странам поставщиков
CREATE OR REPLACE VIEW public.vw_mart_suppliers_by_country AS
SELECT
    supplier_country,
    COUNT(DISTINCT supplier_name)   AS suppliers_count,
    COUNT(*)                        AS orders_count,
    SUM(sale_quantity)              AS total_quantity,
    ROUND(SUM(sale_total_price), 2) AS total_revenue
FROM public.raw_sales
GROUP BY supplier_country
ORDER BY total_revenue DESC, orders_count DESC;


-- ============================================================================
-- 6. Витрина качества продукции
-- ============================================================================

-- 6.1 Продукты с наивысшим и наименьшим рейтингом (топ-10 и антитоп-10)
CREATE OR REPLACE VIEW public.vw_mart_quality_top_bottom_rated AS
WITH product_ratings AS (
    SELECT
        product_name,
        product_brand,
        product_category,
        product_name || ' — ' || product_brand || ' (' || product_category || ')' AS product_label,
        ROUND(AVG(product_rating), 2)   AS avg_rating,
        SUM(product_reviews)            AS total_reviews,
        SUM(sale_quantity)              AS total_quantity_sold,
        ROUND(SUM(sale_total_price), 2) AS total_revenue
    FROM public.raw_sales
    GROUP BY product_name, product_brand, product_category
)
(
    SELECT 'highest'::TEXT AS rating_group, *
    FROM product_ratings
    ORDER BY avg_rating DESC, total_reviews DESC
    LIMIT 10
)
UNION ALL
(
    SELECT 'lowest'::TEXT AS rating_group, *
    FROM product_ratings
    ORDER BY avg_rating ASC, total_reviews DESC
    LIMIT 10
);

-- 6.2 Корреляция между рейтингом и объемом продаж (в целом и по категориям)
CREATE OR REPLACE VIEW public.vw_mart_quality_rating_sales_corr AS
SELECT
    'ALL'::VARCHAR(100) AS scope,
    COUNT(*)            AS records_count,
    ROUND(CORR(product_rating, sale_quantity)::NUMERIC, 4)    AS corr_rating_quantity,
    ROUND(CORR(product_rating, sale_total_price)::NUMERIC, 4) AS corr_rating_revenue,
    ROUND(AVG(product_rating), 2)   AS avg_rating,
    ROUND(AVG(sale_quantity), 2)    AS avg_quantity,
    ROUND(AVG(sale_total_price), 2) AS avg_revenue
FROM public.raw_sales
UNION ALL
SELECT
    product_category    AS scope,
    COUNT(*)            AS records_count,
    ROUND(CORR(product_rating, sale_quantity)::NUMERIC, 4)    AS corr_rating_quantity,
    ROUND(CORR(product_rating, sale_total_price)::NUMERIC, 4) AS corr_rating_revenue,
    ROUND(AVG(product_rating), 2)   AS avg_rating,
    ROUND(AVG(sale_quantity), 2)    AS avg_quantity,
    ROUND(AVG(sale_total_price), 2) AS avg_revenue
FROM public.raw_sales
GROUP BY product_category
ORDER BY scope;

-- 6.2b Объем продаж по диапазонам рейтинга (удобно для графиков в Metabase)
CREATE OR REPLACE VIEW public.vw_mart_quality_rating_buckets AS
SELECT
    CASE
        WHEN product_rating < 2.0 THEN '1.0 - 1.9'
        WHEN product_rating < 3.0 THEN '2.0 - 2.9'
        WHEN product_rating < 4.0 THEN '3.0 - 3.9'
        ELSE '4.0 - 5.0'
    END AS rating_bucket,
    COUNT(*)                        AS orders_count,
    SUM(sale_quantity)              AS total_quantity_sold,
    ROUND(SUM(sale_total_price), 2) AS total_revenue,
    ROUND(AVG(sale_quantity), 2)    AS avg_quantity_per_order,
    ROUND(AVG(sale_total_price), 2) AS avg_revenue_per_order
FROM public.raw_sales
GROUP BY 1
ORDER BY 1;

-- 6.3 Продукты с наибольшим количеством отзывов
CREATE OR REPLACE VIEW public.vw_mart_quality_most_reviewed AS
SELECT
    product_name,
    product_brand,
    product_category,
    product_name || ' — ' || product_brand || ' (' || product_category || ')' AS product_label,
    SUM(product_reviews)            AS total_reviews,
    ROUND(AVG(product_rating), 2)   AS avg_rating,
    SUM(sale_quantity)              AS total_quantity_sold,
    ROUND(SUM(sale_total_price), 2) AS total_revenue
FROM public.raw_sales
GROUP BY product_name, product_brand, product_category
ORDER BY total_reviews DESC, avg_rating DESC
LIMIT 10;
