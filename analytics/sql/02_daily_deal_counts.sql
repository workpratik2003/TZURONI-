-- ============================================================
-- analytics/sql/02_daily_deal_counts.sql
-- Business question: How many deals were recorded each day,
-- broken down by deal type?
-- Useful for: trend chart on the Power BI / Streamlit overview page.
-- ============================================================

SELECT
    deal_date,
    deal_type,
    COUNT(*)                              AS deal_count,
    COUNT(CASE WHEN transaction_type = 'BUY'  THEN 1 END) AS buy_count,
    COUNT(CASE WHEN transaction_type = 'SELL' THEN 1 END) AS sell_count,
    -- Quantity: SUM is meaningful only when all source records carry this field.
    -- NULL quantities are excluded from SUM automatically.
    SUM(quantity)                         AS total_quantity,
    COUNT(CASE WHEN quantity IS NULL THEN 1 END) AS missing_quantity_count
FROM
    market_deals
WHERE
    deal_date IS NOT NULL          -- exclude records whose date could not be parsed
GROUP BY
    deal_date,
    deal_type
ORDER BY
    deal_date DESC,
    deal_type;

-- ── With optional date-range filter (parameterise at runtime) ─────────────────
-- Replace :start_date and :end_date with actual dates when filtering.
-- Example: WHERE deal_date BETWEEN '2024-01-01' AND '2024-12-31'
