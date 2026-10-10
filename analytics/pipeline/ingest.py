"""
analytics/pipeline/ingest.py
──────────────────────────────────────────────────────────────────────────────
Data ingestion layer for NSE bulk and block deal data.

Design goals
────────────
• Reuses the existing infrastructure.nse_client connector – no duplicate connector.
• Supports live NSE data (when USE_LIVE_NSE=true) AND an explicitly labelled
  sample CSV for development/testing.  Sample data is NEVER silently presented
  as live market data.
• Normalises all raw column names into a documented internal schema.
• Handles missing values, duplicates, bad numerics and inconsistent date formats.
• Tracks records received / accepted / rejected / deduplicated.
• Safe to re-run (idempotent).
• Never logs API keys, passwords, or raw credential strings.
"""

import logging
import sys
import os
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Optional
import pandas as pd
import numpy as np

# ── make project root importable ────────────────────────────────────────────
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from analytics.pipeline.config import load_config

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Documented internal schema
# ─────────────────────────────────────────────────────────────────────────────
INTERNAL_COLUMNS = [
    "deal_id",           # str  — stable dedup key (symbol + date + client_name + deal_type)
    "deal_type",         # str  — "BULK" | "BLOCK"
    "symbol",            # str  — normalised NSE ticker (upper-cased, stripped)
    "company_name",      # str  — full company name as provided by NSE; nullable
    "deal_date",         # date — parsed trade date; nullable if unparseable
    "client_name",       # str  — counter-party name; nullable
    "transaction_type",  # str  — "BUY" | "SELL" | "UNKNOWN"
    "quantity",          # float — lot/share quantity; NaN if missing/invalid
    "trade_price",       # float — price per unit; NaN if missing/invalid
    "source_type",       # str  — "LIVE" | "SAMPLE"
    "ingested_at",       # datetime — UTC ingestion timestamp
    "_raw_source",       # str  — JSON-serialised original row (for traceability)
]

# ─────────────────────────────────────────────────────────────────────────────
# Column-name mappings (NSE field names → internal names)
# These reflect actual nsepython bulk/block deal response fields.
# If the NSE API changes its schema, only this mapping needs updating.
# ─────────────────────────────────────────────────────────────────────────────
BULK_COL_MAP = {
    "Symbol":           "symbol",
    "Security Name":    "company_name",
    "Date":             "deal_date",
    "Client Name":      "client_name",
    "Buy/Sell":         "transaction_type",
    "Quantity Traded":  "quantity",
    "Trade Price / Wt Avg Price": "trade_price",
    # Alternate spellings occasionally seen in nsepython responses
    "Quantity":         "quantity",
    "Trade Price":      "trade_price",
    "BD_DT_DATE":       "deal_date",
    "BD_SYMBOL":        "symbol",
    "BD_SCRIP_NAME":    "company_name",
    "BD_CLIENT_NAME":   "client_name",
    "BD_BUY_SELL":      "transaction_type",
    "BD_QTY_TRD":       "quantity",
    "BD_TP_WATP":       "trade_price",
}

BLOCK_COL_MAP = {
    "Symbol":           "symbol",
    "Security Name":    "company_name",
    "Date":             "deal_date",
    "Client Name":      "client_name",
    "Buy/Sell":         "transaction_type",
    "Quantity Traded":  "quantity",
    "Trade Price / Wt Avg Price": "trade_price",
    "Quantity":         "quantity",
    "Trade Price":      "trade_price",
    "BD_DT_DATE":       "deal_date",
    "BD_SYMBOL":        "symbol",
    "BD_SCRIP_NAME":    "company_name",
    "BD_CLIENT_NAME":   "client_name",
    "BD_BUY_SELL":      "transaction_type",
    "BD_QTY_TRD":       "quantity",
    "BD_TP_WATP":       "trade_price",
}

SAMPLE_COL_MAP = {**BULK_COL_MAP, **BLOCK_COL_MAP}   # union; sample CSV uses same names


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _parse_date(val) -> Optional[datetime]:
    """Attempt to parse various date string formats. Returns None on failure."""
    if pd.isna(val) or val is None:
        return None
    s = str(val).strip()
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    logger.debug("Could not parse date: %r", s)
    return None


def _parse_numeric(val) -> float:
    """Convert string/numeric to float.  Returns NaN on failure – never 0."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    s = str(val).strip().replace(",", "").replace("₹", "").replace("-", "")
    if s == "" or s.lower() in ("n/a", "na", "nil", "nan", "none"):
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan


def _normalise_tx_type(val) -> str:
    if pd.isna(val) or val is None:
        return "UNKNOWN"
    s = str(val).strip().upper()
    if s in ("B", "BUY", "PURCHASE"):
        return "BUY"
    if s in ("S", "SELL", "SALE"):
        return "SELL"
    return "UNKNOWN"


def _make_deal_id(row: pd.Series) -> str:
    """Stable deduplication key derived from business attributes."""
    parts = [
        str(row.get("symbol", "")).upper().strip(),
        str(row.get("deal_date", "")).strip(),
        str(row.get("client_name", "")).strip().upper(),
        str(row.get("deal_type", "")).strip(),
        str(row.get("transaction_type", "")).strip(),
    ]
    return "|".join(parts)


def _raw_json(row: pd.Series) -> str:
    """Serialise original row to JSON string for traceability."""
    try:
        return row.to_json()
    except Exception:
        return "{}"


# ─────────────────────────────────────────────────────────────────────────────
# Core normalisation
# ─────────────────────────────────────────────────────────────────────────────

def _normalise_df(df: pd.DataFrame, deal_type: str,
                  col_map: dict, source_type: str) -> Tuple[pd.DataFrame, dict]:
    """
    Normalise a raw DataFrame to the internal schema.

    Returns (normalised_df, stats_dict).
    """
    stats = {
        "received": len(df),
        "rejected": 0,
        "deduplicated": 0,
        "accepted": 0,
    }

    if df.empty:
        return pd.DataFrame(columns=INTERNAL_COLUMNS), stats

    # 1. Rename known columns ─────────────────────────────────────────────────
    # Build a concrete rename map using only columns present in this DataFrame
    rename = {k: v for k, v in col_map.items() if k in df.columns}
    df = df.rename(columns=rename)

    # 2. Add mandatory constant fields ────────────────────────────────────────
    df["deal_type"] = deal_type
    df["source_type"] = source_type
    df["ingested_at"] = datetime.now(timezone.utc)

    # 3. Ensure all internal columns exist (fill with NaN if absent) ──────────
    for col in ["symbol", "company_name", "deal_date",
                "client_name", "transaction_type", "quantity", "trade_price"]:
        if col not in df.columns:
            df[col] = np.nan

    # 4. Type coercions ────────────────────────────────────────────────────────
    df["symbol"] = df["symbol"].astype(str).str.strip().str.upper()
    df["company_name"] = df["company_name"].astype(str).str.strip().replace("nan", np.nan)
    df["client_name"] = df["client_name"].astype(str).str.strip().replace("nan", np.nan)
    df["deal_date"] = df["deal_date"].apply(_parse_date)
    df["transaction_type"] = df["transaction_type"].apply(_normalise_tx_type)
    df["quantity"] = df["quantity"].apply(_parse_numeric)
    df["trade_price"] = df["trade_price"].apply(_parse_numeric)

    # 5. Reject rows with no usable symbol ────────────────────────────────────
    mask_bad_symbol = df["symbol"].isin(["", "NAN", "NONE", "N/A"])
    rejected_count = mask_bad_symbol.sum()
    stats["rejected"] += int(rejected_count)
    df = df[~mask_bad_symbol].copy()

    # 6. Raw source column (for traceability) ─────────────────────────────────
    df["_raw_source"] = df.apply(_raw_json, axis=1)

    # 7. Deduplication key ────────────────────────────────────────────────────
    df["deal_id"] = df.apply(_make_deal_id, axis=1)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["deal_id"])
    stats["deduplicated"] += before_dedup - len(df)

    # 8. Final column selection ───────────────────────────────────────────────
    df = df.reindex(columns=INTERNAL_COLUMNS)

    stats["accepted"] = len(df)
    return df, stats


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def load_sample_data(path: str) -> pd.DataFrame:
    """
    Load the explicitly-labelled sample CSV dataset.
    Clearly marks source_type = 'SAMPLE' in every returned row.
    Raises FileNotFoundError if the file is missing.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Sample dataset not found at: {path}\n"
            "Run analytics/data/generate_sample.py to create it."
        )
    df = pd.read_csv(path)
    logger.info("[SAMPLE DATA] Loading %d rows from %s — NOT live market data.", len(df), path)
    return df


def ingest_from_live_nse() -> Tuple[pd.DataFrame, dict]:
    """
    Fetch bulk + block deals from the live NSE connector and normalise them.
    Requires USE_LIVE_NSE=true and a working nsepython installation.
    """
    try:
        from infrastructure.nse_client import fetch_recent_deals
    except ImportError as exc:
        logger.error("Cannot import NSE connector: %s", exc)
        raise

    logger.info("Fetching live NSE deals …")
    raw = fetch_recent_deals()

    bulk_records = raw.get("bulk_deals", [])
    block_records = raw.get("block_deals", [])
    logger.info("Live NSE: %d bulk, %d block records received.", len(bulk_records), len(block_records))

    bulk_df = pd.DataFrame(bulk_records) if bulk_records else pd.DataFrame()
    block_df = pd.DataFrame(block_records) if block_records else pd.DataFrame()

    bulk_norm, bulk_stats = _normalise_df(bulk_df, "BULK", BULK_COL_MAP, "LIVE")
    block_norm, block_stats = _normalise_df(block_df, "BLOCK", BLOCK_COL_MAP, "LIVE")

    combined = pd.concat([bulk_norm, block_norm], ignore_index=True)
    combined_stats = {
        "received":     bulk_stats["received"]     + block_stats["received"],
        "rejected":     bulk_stats["rejected"]     + block_stats["rejected"],
        "deduplicated": bulk_stats["deduplicated"] + block_stats["deduplicated"],
        "accepted":     bulk_stats["accepted"]     + block_stats["accepted"],
        "source":       "LIVE",
    }
    logger.info("Live ingestion summary: %s", combined_stats)
    return combined, combined_stats


def ingest_from_sample(path: Optional[str] = None) -> Tuple[pd.DataFrame, dict]:
    """
    Ingest the labelled sample CSV.  Used for development and testing.
    Every row is explicitly marked source_type = 'SAMPLE'.
    """
    cfg = load_config()
    data_path = path or cfg["sample_data_path"]
    raw_df = load_sample_data(data_path)

    # Sample CSV may contain a deal_type column; if not, default to BULK
    if "deal_type" in raw_df.columns:
        bulk_df = raw_df[raw_df["deal_type"].str.upper() == "BULK"].copy()
        block_df = raw_df[raw_df["deal_type"].str.upper() == "BLOCK"].copy()
    else:
        bulk_df = raw_df.copy()
        block_df = pd.DataFrame()

    bulk_norm, bulk_stats = _normalise_df(bulk_df, "BULK", SAMPLE_COL_MAP, "SAMPLE")
    block_norm, block_stats = _normalise_df(block_df, "BLOCK", SAMPLE_COL_MAP, "SAMPLE")

    combined = pd.concat([bulk_norm, block_norm], ignore_index=True)
    combined_stats = {
        "received":     bulk_stats["received"]     + block_stats["received"],
        "rejected":     bulk_stats["rejected"]     + block_stats["rejected"],
        "deduplicated": bulk_stats["deduplicated"] + block_stats["deduplicated"],
        "accepted":     bulk_stats["accepted"]     + block_stats["accepted"],
        "source":       "SAMPLE",
    }
    logger.info("[SAMPLE DATA] Sample ingestion summary: %s", combined_stats)
    return combined, combined_stats


def run_ingestion(use_live: Optional[bool] = None) -> Tuple[pd.DataFrame, dict]:
    """
    Entry point.  Decides live vs sample based on USE_LIVE_NSE env var
    or the optional override argument.
    """
    cfg = load_config()
    live = cfg["use_live_nse"] if use_live is None else use_live

    if live:
        try:
            return ingest_from_live_nse()
        except Exception as exc:
            logger.warning(
                "Live NSE ingestion failed (%s). "
                "Falling back to SAMPLE dataset. "
                "Dashboard will clearly label data as SAMPLE.", exc
            )
    return ingest_from_sample()
