-- ============================================================
-- analytics/sql/04_top_symbols.sql
-- Business question: Which stocks appear most frequently in bulk/block deals?
-- Useful for: Stock-level analysis page in the dashboard.
-- ============================================================

-- A. Top symbols by deal frequency (count of records)
SELECT
    symbol,
    MAX(company_name)                  AS company_name,   -- take any non-null name
    deal_type,
    COUNT(*)                           AS deal_count,
    COUNT(CASE WHEN transaction_type = 'BUY'  THEN 1 END) AS buy_count,
    COUNT(CASE WHEN transaction_type = 'SELL' THEN 1 END) AS sell_count,
    ROUND(
        100.0 * COUNT(CASE WHEN transaction_type = 'BUY' THEN 1 END) / COUNT(*),
        1
    )                                  AS buy_pct,
    MIN(deal_date)                     AS first_deal_date,
    MAX(deal_date)                     AS last_deal_date
FROM
    market_deals
GROUP BY
    symbol,
    deal_type
ORDER BY
    deal_count DESC
LIMIT 30;


-- B. Top symbols by total transaction quantity
-- NOTE: This measures deal frequency in shares/lots, NOT monetary value.
-- High quantity alone does not imply bullish sentiment or future performance.
SELECT
    symbol,
    MAX(company_name)                  AS company_name,
    deal_type,
    COUNT(*)                           AS deal_count,
    SUM(quantity)                      AS total_quantity,
    ROUND(AVG(quantity)::NUMERIC, 0)   AS avg_quantity_per_deal,
    COUNT(CASE WHEN quantity IS NULL THEN 1 END) AS missing_qty_rows
FROM
    market_deals
WHERE
    quantity IS NOT NULL               -- only rows with valid quantity
GROUP BY
    symbol,
    deal_type
ORDER BY
    total_quantity DESC
LIMIT 30;
