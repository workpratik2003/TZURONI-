-- ============================================================
-- analytics/sql/06_price_stats.sql
-- Business question: What is the price distribution for deals?
-- Includes average, median (via percentile) and outlier detection.
--
-- NOTE on monetary turnover:
--   We do NOT compute quantity × trade_price as a "total value" metric.
--   NSE bulk deal "Quantity Traded" is in units of shares/lots, and
--   "Trade Price / Wt Avg Price" is in INR per share.  However, the
--   weighted-average price field rounds to 2 decimal places and may not
--   represent a precise execution price.  Any turnover calculation should
--   be validated against exchange confirmation data before use.
-- ============================================================

-- A. Overall price statistics by deal type
SELECT
    deal_type,
    COUNT(*)                                       AS deals_with_price,
    ROUND(MIN(trade_price)::NUMERIC,  2)           AS min_price,
    ROUND(MAX(trade_price)::NUMERIC,  2)           AS max_price,
    ROUND(AVG(trade_price)::NUMERIC,  2)           AS avg_price,
    ROUND(PERCENTILE_CONT(0.5)
          WITHIN GROUP (ORDER BY trade_price)::NUMERIC, 2) AS median_price,
    ROUND(STDDEV(trade_price)::NUMERIC, 2)         AS stddev_price
FROM
    market_deals
WHERE
    trade_price IS NOT NULL
GROUP BY
    deal_type
ORDER BY
    deal_type;


-- B. Outlier detection — deals with price more than 3σ from the mean
WITH stats AS (
    SELECT
        symbol,
        AVG(trade_price)   AS mu,
        STDDEV(trade_price) AS sigma
    FROM market_deals
    WHERE trade_price IS NOT NULL
    GROUP BY symbol
    HAVING COUNT(*) >= 5   -- only flag symbols with enough data points
)
SELECT
    md.deal_id,
    md.symbol,
    md.deal_date,
    md.deal_type,
    md.trade_price,
    ROUND(stats.mu::NUMERIC,    2)  AS symbol_avg_price,
    ROUND(stats.sigma::NUMERIC, 2)  AS symbol_price_stddev,
    ROUND(
        ABS(md.trade_price - stats.mu) / NULLIF(stats.sigma, 0), 2
    )                               AS z_score,
    'Price > 3 sigma from symbol mean'::TEXT AS outlier_reason
FROM
    market_deals  md
    JOIN stats ON md.symbol = stats.symbol
WHERE
    trade_price IS NOT NULL
    AND stats.sigma > 0
    AND ABS(md.trade_price - stats.mu) > 3 * stats.sigma
ORDER BY
    z_score DESC;


-- C. Price statistics per symbol (for Power BI symbol-level page)
SELECT
    symbol,
    MAX(company_name)                              AS company_name,
    deal_type,
    COUNT(*)                                       AS deal_count,
    ROUND(AVG(trade_price)::NUMERIC,  2)           AS avg_price,
    ROUND(PERCENTILE_CONT(0.5)
          WITHIN GROUP (ORDER BY trade_price)::NUMERIC, 2) AS median_price,
    ROUND(MIN(trade_price)::NUMERIC,  2)           AS min_price,
    ROUND(MAX(trade_price)::NUMERIC,  2)           AS max_price
FROM
    market_deals
WHERE
    trade_price IS NOT NULL
GROUP BY
    symbol,
    deal_type
ORDER BY
    deal_count DESC
LIMIT 50;
