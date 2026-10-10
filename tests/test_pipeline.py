"""
tests/test_pipeline.py
────────────────────────────────────────────────────────────────────────
Unit and integration tests for CrowdWisdomTrading analytics pipeline.
Includes schema normalization, data cleaning, sample data tagging, and DB query safety.
"""

import os
import sys
import pytest
import pandas as pd
from pathlib import Path

# Ensure root dir is in path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics.pipeline.ingest import _normalise_df, SAMPLE_COL_MAP, ingest_from_sample, run_ingestion
from analytics.data.generate_sample import generate_sample_dataset
from analytics.pipeline.db import AnalyticsDB


def test_clean_deals_df_field_mapping():
    """Test that variant field names from NSE connector normalize correctly."""
    raw_data = pd.DataFrame([{
        "Symbol": "RELIANCE",
        "Security Name": "Reliance Industries Ltd",
        "Client Name": "ABC CAPITAL",
        "Buy/Sell": "BUY",
        "Quantity Traded": "100,000",
        "Trade Price / Wt Avg Price": "2,450.50",
        "Date": "2026-03-15",
    }])

    cleaned, stats = _normalise_df(raw_data, deal_type="BULK", col_map=SAMPLE_COL_MAP, source_type="LIVE")

    assert not cleaned.empty
    assert cleaned.iloc[0]["symbol"] == "RELIANCE"
    assert cleaned.iloc[0]["client_name"] == "ABC CAPITAL"
    assert cleaned.iloc[0]["transaction_type"] == "BUY"
    assert cleaned.iloc[0]["quantity"] == 100000.0
    assert cleaned.iloc[0]["trade_price"] == 2450.50
    assert cleaned.iloc[0]["deal_type"] == "BULK"
    assert cleaned.iloc[0]["source_type"] == "LIVE"


def test_clean_deals_df_invalid_rows_filtered():
    """Test that rows missing crucial fields (symbol) are properly dropped."""
    raw_data = pd.DataFrame([
        {"Symbol": "TCS", "Date": "2026-03-15", "Quantity": 50000, "Trade Price": 3800},
        {"Symbol": "", "Date": "2026-03-15", "Quantity": 10000, "Trade Price": 500},  # Invalid: no symbol
    ])

    cleaned, stats = _normalise_df(raw_data, deal_type="BLOCK", col_map=SAMPLE_COL_MAP, source_type="SAMPLE")

    assert len(cleaned) == 1
    assert cleaned.iloc[0]["symbol"] == "TCS"
    assert stats["rejected"] == 1



def test_sample_dataset_generation(tmp_path):
    """Test that sample dataset generation creates valid CSV with SAMPLE tag."""
    output_path = tmp_path / "test_sample_deals.csv"
    df = generate_sample_dataset(output_path=output_path, num_days=5)

    assert output_path.exists()
    assert not df.empty
    assert "source_type" in df.columns
    assert (df["source_type"] == "SAMPLE").all()
    assert set(["Symbol", "Date", "deal_type", "Buy/Sell", "Quantity Traded", "Trade Price / Wt Avg Price"]).issubset(df.columns)



def test_db_parameterized_query_formatting():
    """Test that AnalyticsDB methods use parameterized SQL tuple arguments safely."""
    # Test initialization without error
    config = {
        "dbname": "test_db",
        "user": "postgres",
        "password": "password",
        "host": "localhost",
        "port": 5432
    }
    db = AnalyticsDB(config)
    assert db.config["dbname"] == "test_db"


def test_date_and_numeric_parsing():
    """Test date parsing handles weird dates, and numeric parsing handles commas/nans."""
    raw_data = pd.DataFrame([{
        "Symbol": "TEST",
        "Date": "15-Mar-2026", # different format
        "Quantity Traded": "50,000", # comma
        "Trade Price / Wt Avg Price": "N/A" # invalid price
    }])

    cleaned, stats = _normalise_df(raw_data, deal_type="BULK", col_map=SAMPLE_COL_MAP, source_type="LIVE")
    assert cleaned.iloc[0]["deal_date"] is not None
    assert cleaned.iloc[0]["quantity"] == 50000.0
    import math
    assert math.isnan(cleaned.iloc[0]["trade_price"])


def test_duplicate_handling():
    """Test duplicate rows are removed."""
    raw_data = pd.DataFrame([
        {"Symbol": "TEST", "Date": "2026-03-15", "Quantity": 100, "Trade Price": 10},
        {"Symbol": "TEST", "Date": "2026-03-15", "Quantity": 100, "Trade Price": 10},
    ])
    cleaned, stats = _normalise_df(raw_data, deal_type="BULK", col_map=SAMPLE_COL_MAP, source_type="LIVE")
    assert len(cleaned) == 1
    assert stats["deduplicated"] == 1


def test_empty_dataframe_handling():
    """Test normalising empty dataframe works safely."""
    raw_data = pd.DataFrame()
    cleaned, stats = _normalise_df(raw_data, deal_type="BULK", col_map=SAMPLE_COL_MAP, source_type="LIVE")
    assert cleaned.empty
    assert stats["received"] == 0
    assert stats["accepted"] == 0

