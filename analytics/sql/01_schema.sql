-- ============================================================
-- analytics/sql/01_schema.sql
-- CrowdWisdomTrading Analytics Database Schema
-- Idempotent — safe to run multiple times (IF NOT EXISTS everywhere)
-- ============================================================

-- ── Main deals table ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS market_deals (
    deal_id          TEXT        NOT NULL,
    deal_type        TEXT        NOT NULL
                                 CHECK (deal_type IN ('BULK', 'BLOCK')),
    symbol           TEXT        NOT NULL,
    company_name     TEXT,
    deal_date        DATE,
    client_name      TEXT,
    transaction_type TEXT
                                 CHECK (transaction_type IN ('BUY', 'SELL', 'UNKNOWN')),
    -- Numeric fields: NULL = genuinely missing; 0 means exactly zero (rare but valid)
    quantity         NUMERIC(20, 2),
    trade_price      NUMERIC(20, 4),
    source_type      TEXT        NOT NULL
                                 CHECK (source_type IN ('LIVE', 'SAMPLE')),
    ingested_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    _raw_source      TEXT,        -- JSON snapshot of original record for traceability
    PRIMARY KEY (deal_id)        -- natural dedup key prevents double-inserts
);

COMMENT ON TABLE  market_deals IS
  'Normalised NSE bulk and block deal records ingested by the analytics pipeline.
   source_type=SAMPLE indicates synthetic/development data, never live market data.';

COMMENT ON COLUMN market_deals.quantity    IS 'Number of shares/lots. NULL = not provided by source.';
COMMENT ON COLUMN market_deals.trade_price IS 'Weighted average trade price per unit. NULL = not provided.';
COMMENT ON COLUMN market_deals._raw_source IS 'Original record as received from NSE / sample CSV, JSON-encoded.';

-- ── Ingestion audit log ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS ingestion_log (
    id             SERIAL      PRIMARY KEY,
    run_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_type    TEXT        NOT NULL,
    records_in     INT         NOT NULL,
    records_ok     INT         NOT NULL,
    records_reject INT         NOT NULL,
    records_dedup  INT         NOT NULL,
    notes          TEXT
);

COMMENT ON TABLE ingestion_log IS
  'Audit trail of every ingestion run: records received, accepted, rejected, deduplicated.';

-- ── Indexes ────────────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_md_symbol    ON market_deals (symbol);
CREATE INDEX IF NOT EXISTS idx_md_date      ON market_deals (deal_date);
CREATE INDEX IF NOT EXISTS idx_md_deal_type ON market_deals (deal_type);
CREATE INDEX IF NOT EXISTS idx_md_source    ON market_deals (source_type);
CREATE INDEX IF NOT EXISTS idx_md_tx_type   ON market_deals (transaction_type);
CREATE INDEX IF NOT EXISTS idx_md_date_sym  ON market_deals (deal_date, symbol);
