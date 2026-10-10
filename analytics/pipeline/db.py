"""
analytics/pipeline/db.py
──────────────────────────────────────────────────────────────────────────────
PostgreSQL analytics store for market deals data.

Design principles
─────────────────
• Connects only through environment variables — no credentials in code.
• Parameterised queries throughout — no string interpolation for user data.
• Uses ON CONFLICT DO NOTHING for idempotent upserts (safe to re-run).
• Analytics schema is separate from FAISS/chatbot files.
• No ORM — plain psycopg2 for portability and transparency.
"""

import json
import logging
import sys
import os
from contextlib import contextmanager
from typing import Optional
import pandas as pd

# ── project root ──────────────────────────────────────────────────────────────
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from analytics.pipeline.config import load_config, build_dsn

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Connection management
# ─────────────────────────────────────────────────────────────────────────────

def _get_connection():
    """Open a new psycopg2 connection. Raises ImportError if psycopg2 is absent."""
    try:
        import psycopg2
    except ImportError:
        raise ImportError(
            "psycopg2-binary is not installed. "
            "Run: pip install psycopg2-binary"
        )
    cfg = load_config()
    # DSN is logged without the password
    logger.debug(
        "Connecting to PostgreSQL at %s:%s/%s",
        cfg["pg_host"], cfg["pg_port"], cfg["pg_db"]
    )
    dsn = build_dsn(cfg)
    return psycopg2.connect(dsn)


@contextmanager
def get_conn():
    """Context manager: yields a connection, commits on success, rolls back on error."""
    conn = _get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Schema initialisation
# ─────────────────────────────────────────────────────────────────────────────

CREATE_SCHEMA_SQL = """
-- ============================================================
-- CrowdWisdomTrading Analytics Schema
-- Run once (idempotent — uses IF NOT EXISTS everywhere).
-- ============================================================

CREATE TABLE IF NOT EXISTS market_deals (
    deal_id          TEXT        NOT NULL,
    deal_type        TEXT        NOT NULL CHECK (deal_type IN ('BULK', 'BLOCK')),
    symbol           TEXT        NOT NULL,
    company_name     TEXT,
    deal_date        DATE,
    client_name      TEXT,
    transaction_type TEXT        CHECK (transaction_type IN ('BUY', 'SELL', 'UNKNOWN')),
    quantity         NUMERIC(20, 2),
    trade_price      NUMERIC(20, 4),
    source_type      TEXT        NOT NULL CHECK (source_type IN ('LIVE', 'SAMPLE')),
    ingested_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    _raw_source      TEXT,                       -- JSON of original record for traceability
    PRIMARY KEY (deal_id)                        -- natural dedup key
);

-- Useful indexes for Power BI / Streamlit queries
CREATE INDEX IF NOT EXISTS idx_md_symbol    ON market_deals (symbol);
CREATE INDEX IF NOT EXISTS idx_md_date      ON market_deals (deal_date);
CREATE INDEX IF NOT EXISTS idx_md_deal_type ON market_deals (deal_type);
CREATE INDEX IF NOT EXISTS idx_md_source    ON market_deals (source_type);

-- Ingestion audit log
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
"""


def init_schema():
    """Create tables and indexes if they don't already exist."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_SCHEMA_SQL)
    logger.info("Analytics schema initialised (idempotent).")


# ─────────────────────────────────────────────────────────────────────────────
# Write
# ─────────────────────────────────────────────────────────────────────────────

INSERT_SQL = """
INSERT INTO market_deals
    (deal_id, deal_type, symbol, company_name, deal_date, client_name,
     transaction_type, quantity, trade_price, source_type, ingested_at, _raw_source)
VALUES
    (%(deal_id)s, %(deal_type)s, %(symbol)s, %(company_name)s, %(deal_date)s,
     %(client_name)s, %(transaction_type)s, %(quantity)s, %(trade_price)s,
     %(source_type)s, %(ingested_at)s, %(_raw_source)s)
ON CONFLICT (deal_id) DO NOTHING;
"""

LOG_SQL = """
INSERT INTO ingestion_log (source_type, records_in, records_ok, records_reject, records_dedup, notes)
VALUES (%(source_type)s, %(records_in)s, %(records_ok)s, %(records_reject)s, %(records_dedup)s, %(notes)s);
"""


def upsert_deals(df: pd.DataFrame, stats: dict, notes: str = "") -> int:
    """
    Upsert a normalised deals DataFrame into market_deals.
    ON CONFLICT DO NOTHING makes this idempotent.
    Returns the number of rows inserted (excluding conflicts).
    """
    if df.empty:
        logger.warning("upsert_deals called with empty DataFrame — nothing to write.")
        return 0

    import psycopg2.extras  # noqa
    records = df.to_dict(orient="records")

    # Replace pandas NaN / NaT with None (psycopg2 maps None → NULL)
    import math
    def _clean(v):
        if v is None:
            return None
        if isinstance(v, float) and math.isnan(v):
            return None
        if str(v) == "NaT":
            return None
        return v

    cleaned = [{k: _clean(v) for k, v in r.items()} for r in records]

    inserted = 0
    with get_conn() as conn:
        with conn.cursor() as cur:
            for row in cleaned:
                cur.execute(INSERT_SQL, row)
                inserted += cur.rowcount

            # Write audit entry
            cur.execute(LOG_SQL, {
                "source_type":    stats.get("source", "UNKNOWN"),
                "records_in":     stats.get("received", 0),
                "records_ok":     stats.get("accepted", 0),
                "records_reject": stats.get("rejected", 0),
                "records_dedup":  stats.get("deduplicated", 0),
                "notes":          notes,
            })

    logger.info("Upserted %d rows (conflicts silently skipped).", inserted)
    return inserted


# ─────────────────────────────────────────────────────────────────────────────
# Read helpers (used by Streamlit app and notebooks)
# ─────────────────────────────────────────────────────────────────────────────

def query_df(sql: str, params=None) -> pd.DataFrame:
    """Execute a SELECT query and return results as a DataFrame."""
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def is_postgres_available() -> bool:
    """Return True if a PostgreSQL connection can be established."""
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True
    except Exception as exc:
        logger.debug("PostgreSQL not available: %s", exc)
        return False


class AnalyticsDB:
    """Object-oriented wrapper around PostgreSQL analytics functions."""
    def __init__(self, config=None):
        self.config = config or load_config()
        self.conn = None

    def connect(self) -> bool:
        """Attempt connection."""
        try:
            self.conn = _get_connection()
            return True
        except Exception:
            return False

    def fetch_all(self, query: str, params=None) -> list:
        """Fetch all rows as dictionaries."""
        if not self.conn or self.conn.closed:
            if not self.connect():
                return []
        import psycopg2.extras
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def close(self):
        """Close connection."""
        if self.conn and not self.conn.closed:
            self.conn.close()

