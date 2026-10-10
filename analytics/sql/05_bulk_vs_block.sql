-- ============================================================
-- analytics/sql/05_bulk_vs_block.sql
-- Business question: How do bulk and block deal activity compare?
-- ============================================================

SELECT
    deal_type,
    COUNT(*)                               AS total_deals,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1
    )                                      AS pct_of_all_deals,
    COUNT(DISTINCT symbol)                 AS unique_symbols,
    COUNT(DISTINCT client_name)            AS unique_clients,
    COUNT(CASE WHEN transaction_type = 'BUY'     THEN 1 END) AS buy_deals,
    COUNT(CASE WHEN transaction_type = 'SELL'    THEN 1 END) AS sell_deals,
    COUNT(CASE WHEN transaction_type = 'UNKNOWN' THEN 1 END) AS unknown_tx_deals,
    SUM(quantity)                          AS total_quantity,
    ROUND(AVG(quantity)::NUMERIC, 0)       AS avg_quantity,
    ROUND(AVG(trade_price)::NUMERIC, 2)    AS avg_price,
    MIN(deal_date)                         AS earliest_date,
    MAX(deal_date)                         AS latest_date
FROM
    market_deals
GROUP BY
    deal_type
ORDER BY
    deal_type;


-- ── By transaction direction within each deal type ─────────────────────────────
SELECT
    deal_type,
    transaction_type,
    COUNT(*)                               AS deal_count,
    SUM(quantity)                          AS total_quantity,
    ROUND(AVG(trade_price)::NUMERIC, 2)    AS avg_price
FROM
    market_deals
GROUP BY
    deal_type,
    transaction_type
ORDER BY
    deal_type,
    transaction_type;
