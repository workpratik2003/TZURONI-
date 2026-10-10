-- ============================================================
-- analytics/sql/08_powerbi_views.sql
-- SQL VIEWs designed for direct use by Power BI DirectQuery.
-- Each view is stable, clearly named, and documented.
-- ============================================================

-- ── v_market_deals — base view for Power BI ──────────────────────────────────
CREATE OR REPLACE VIEW v_market_deals AS
SELECT
    deal_id,
    deal_type,
    symbol,
    COALESCE(company_name, symbol)          AS company_name,
    deal_date,
    EXTRACT(YEAR  FROM deal_date)::INT      AS deal_year,
    EXTRACT(MONTH FROM deal_date)::INT      AS deal_month,
    TO_CHAR(deal_date, 'YYYY-Mon')          AS deal_month_label,
    EXTRACT(DOW FROM deal_date)::INT        AS deal_weekday,   -- 0=Sun..6=Sat
    client_name,
    transaction_type,
    quantity,
    trade_price,
    -- quantity IS NULL means the field was absent in the source — not zero
    (quantity    IS NOT NULL)::INT          AS has_quantity,
    (trade_price IS NOT NULL)::INT          AS has_price,
    source_type,
    ingested_at
FROM
    market_deals;

COMMENT ON VIEW v_market_deals IS
  'Base view for Power BI. Adds year/month/weekday columns.
   source_type=SAMPLE = development data, NOT live market data.';


-- ── v_daily_summary — for the overview trend chart ───────────────────────────
CREATE OR REPLACE VIEW v_daily_summary AS
SELECT
    deal_date,
    deal_type,
    source_type,
    COUNT(*)                               AS deal_count,
    COUNT(CASE WHEN transaction_type='BUY'  THEN 1 END) AS buy_count,
    COUNT(CASE WHEN transaction_type='SELL' THEN 1 END) AS sell_count,
    SUM(quantity)                          AS total_quantity,
    COUNT(CASE WHEN quantity IS NULL THEN 1 END) AS missing_qty
FROM
    market_deals
WHERE
    deal_date IS NOT NULL
GROUP BY
    deal_date, deal_type, source_type;

COMMENT ON VIEW v_daily_summary IS
  'Daily deal counts and quantities aggregated by deal type — for trend charts.';


-- ── v_monthly_summary ────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_monthly_summary AS
SELECT
    DATE_TRUNC('month', deal_date)::DATE   AS month_start,
    TO_CHAR(deal_date, 'YYYY-Mon')         AS month_label,
    deal_type,
    source_type,
    COUNT(*)                               AS deal_count,
    COUNT(DISTINCT symbol)                 AS unique_symbols,
    SUM(quantity)                          AS total_quantity,
    ROUND(AVG(trade_price)::NUMERIC, 2)    AS avg_price
FROM
    market_deals
WHERE
    deal_date IS NOT NULL
GROUP BY
    DATE_TRUNC('month', deal_date),
    TO_CHAR(deal_date, 'YYYY-Mon'),
    deal_type, source_type;

COMMENT ON VIEW v_monthly_summary IS
  'Monthly aggregates — for monthly trend page in Power BI.';


-- ── v_symbol_summary — for Stock Analysis page ───────────────────────────────
CREATE OR REPLACE VIEW v_symbol_summary AS
SELECT
    symbol,
    COALESCE(MAX(company_name), symbol)    AS company_name,
    deal_type,
    source_type,
    COUNT(*)                               AS deal_count,
    COUNT(CASE WHEN transaction_type='BUY'  THEN 1 END) AS buy_count,
    COUNT(CASE WHEN transaction_type='SELL' THEN 1 END) AS sell_count,
    SUM(quantity)                          AS total_quantity,
    ROUND(AVG(trade_price)::NUMERIC, 2)    AS avg_price,
    ROUND(PERCENTILE_CONT(0.5)
          WITHIN GROUP (ORDER BY trade_price)::NUMERIC, 2) AS median_price,
    MIN(deal_date)                         AS first_deal_date,
    MAX(deal_date)                         AS last_deal_date
FROM
    market_deals
GROUP BY
    symbol, deal_type, source_type;

COMMENT ON VIEW v_symbol_summary IS
  'Symbol-level aggregates — for Stock Analysis page in Power BI.';


-- ── v_data_quality — for Data Quality page ───────────────────────────────────
CREATE OR REPLACE VIEW v_data_quality AS
SELECT
    source_type,
    COUNT(*)                                          AS total_records,
    COUNT(CASE WHEN deal_date   IS NULL THEN 1 END)   AS missing_date,
    COUNT(CASE WHEN quantity    IS NULL THEN 1 END)   AS missing_quantity,
    COUNT(CASE WHEN trade_price IS NULL THEN 1 END)   AS missing_price,
    COUNT(CASE WHEN client_name IS NULL THEN 1 END)   AS missing_client,
    COUNT(CASE WHEN transaction_type='UNKNOWN' THEN 1 END) AS unknown_tx,
    MAX(deal_date)                                    AS latest_deal_date,
    MAX(ingested_at)                                  AS latest_ingestion
FROM
    market_deals
GROUP BY
    source_type;

COMMENT ON VIEW v_data_quality IS
  'Data quality KPIs for Power BI quality page. Includes data freshness.';
