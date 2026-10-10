-- ============================================================
-- analytics/sql/07_data_quality.sql
-- Business question: What is the quality of the ingested data?
-- Useful for the Trends & Data Quality page.
-- ============================================================

-- A. Overall quality summary
SELECT
    source_type,
    COUNT(*)                                            AS total_records,
    COUNT(CASE WHEN deal_date        IS NULL THEN 1 END) AS missing_date,
    COUNT(CASE WHEN client_name      IS NULL THEN 1 END) AS missing_client,
    COUNT(CASE WHEN company_name     IS NULL THEN 1 END) AS missing_company,
    COUNT(CASE WHEN quantity         IS NULL THEN 1 END) AS missing_quantity,
    COUNT(CASE WHEN trade_price      IS NULL THEN 1 END) AS missing_price,
    COUNT(CASE WHEN transaction_type = 'UNKNOWN' THEN 1 END) AS unknown_tx_type,
    ROUND(
        100.0 * COUNT(CASE WHEN deal_date   IS NULL THEN 1 END) / COUNT(*), 1
    )                                                   AS pct_missing_date,
    ROUND(
        100.0 * COUNT(CASE WHEN quantity    IS NULL THEN 1 END) / COUNT(*), 1
    )                                                   AS pct_missing_qty,
    ROUND(
        100.0 * COUNT(CASE WHEN trade_price IS NULL THEN 1 END) / COUNT(*), 1
    )                                                   AS pct_missing_price
FROM
    market_deals
GROUP BY
    source_type;


-- B. Ingestion run history
SELECT
    id,
    run_at,
    source_type,
    records_in,
    records_ok,
    records_reject,
    records_dedup,
    ROUND(100.0 * records_ok / NULLIF(records_in, 0), 1) AS acceptance_rate_pct,
    notes
FROM
    ingestion_log
ORDER BY
    run_at DESC
LIMIT 30;


-- C. Latest data available date (data freshness indicator for dashboard)
SELECT
    source_type,
    MAX(deal_date)     AS latest_deal_date,
    MAX(ingested_at)   AS latest_ingestion_time
FROM
    market_deals
GROUP BY
    source_type;
