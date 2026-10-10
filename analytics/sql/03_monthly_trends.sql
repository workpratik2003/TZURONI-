-- ============================================================
-- analytics/sql/03_monthly_trends.sql
-- Business question: What is the monthly volume and activity trend?
-- Useful for: trend page on the Power BI overview dashboard.
-- ============================================================

SELECT
    DATE_TRUNC('month', deal_date)::DATE   AS month_start,
    TO_CHAR(deal_date, 'YYYY-Mon')         AS month_label,
    deal_type,
    COUNT(*)                               AS deal_count,
    COUNT(DISTINCT symbol)                 AS unique_symbols,
    COUNT(DISTINCT client_name)            AS unique_clients,
    SUM(quantity)                          AS total_quantity,
    -- Average price: only computed for rows with non-NULL price.
    -- This is an average of trade prices — NOT a market price.
    ROUND(AVG(trade_price)::NUMERIC, 2)    AS avg_trade_price,
    -- Note: quantity × trade_price monetary turnover is NOT computed here.
    -- The units and rounding of NSE fields would require further validation
    -- before any monetary aggregate could be stated reliably.
    COUNT(CASE WHEN quantity    IS NULL THEN 1 END) AS missing_qty_rows,
    COUNT(CASE WHEN trade_price IS NULL THEN 1 END) AS missing_price_rows
FROM
    market_deals
WHERE
    deal_date IS NOT NULL
GROUP BY
    DATE_TRUNC('month', deal_date),
    TO_CHAR(deal_date, 'YYYY-Mon'),
    deal_type
ORDER BY
    month_start DESC,
    deal_type;
